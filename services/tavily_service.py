"""Quota conscious Tavily enrichment that fetches sources before trusting them."""
import ipaddress
import socket
from urllib.parse import urlparse
import urllib.robotparser

import httpx
import trafilatura
from bs4 import BeautifulSoup


class TavilyService:
    TRUSTED_HOSTS = ("linkedin.com", "github.com", "crunchbase.com", "techcrunch.com", "forbes.com", "bloomberg.com", "fortune.com")

    def __init__(self, key: str):
        self.key = key
        self._cache: dict[str, list[dict]] = {}
        self.queries = 0

    @staticmethod
    def _is_public_https(url: str) -> bool:
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname:
            return False
        try:
            addresses = {item[4][0] for item in socket.getaddrinfo(parsed.hostname, parsed.port or 443)}
            return bool(addresses) and all(
                not (ipaddress.ip_address(ip).is_private or ipaddress.ip_address(ip).is_loopback
                     or ipaddress.ip_address(ip).is_link_local or ipaddress.ip_address(ip).is_reserved)
                for ip in addresses
            )
        except Exception:
            return False

    def search_pages(self, domain: str, entity_name: str = "", entity_type: str = "company", missing_fields: list[str] | None = None) -> list[dict]:
        missing = missing_fields or []
        if entity_type == "individual":
            terms = " ".join(missing) or "public contact"
            query = f'"{entity_name}" "{domain}" {terms} GitHub portfolio'
        else:
            query = f'"{entity_name or domain}" "{domain}" official founders leadership LinkedIn'
        if query in self._cache:
            return self._cache[query]
        if not self.key:
            return []
        try:
            response = httpx.post(
                "https://api.tavily.com/search",
                json={"api_key": self.key, "query": query, "max_results": 5, "search_depth": "basic"},
                timeout=20,
            )
            response.raise_for_status()
            self.queries += 1
            results = response.json().get("results", [])
        except Exception:
            return []

        pages = []
        for item in results:
            url = item.get("url", "")
            host = (urlparse(url).hostname or "").lower()
            trusted = host == domain or host.endswith("." + domain) or any(
                host == known or host.endswith("." + known) for known in self.TRUSTED_HOSTS
            )
            if not trusted or not self._is_public_https(url):
                continue
            try:
                robots_url=f"{urlparse(url).scheme}://{urlparse(url).netloc}/robots.txt"
                robots_response=httpx.get(robots_url,timeout=8,follow_redirects=False)
                if robots_response.status_code >= 400:
                    if robots_response.status_code != 404: continue
                    robots_lines=[]
                else:
                    robots_lines=robots_response.text.splitlines()
                robots=urllib.robotparser.RobotFileParser()
                robots.set_url(robots_url); robots.parse(robots_lines)
                if not robots.can_fetch("CodexLeadResearch",url): continue
                page = httpx.get(url, timeout=12, follow_redirects=False,
                                 headers={"User-Agent": "Mozilla/5.0 (compatible; LeadResearch/1.0)"})
                if page.status_code != 200 or "text/html" not in page.headers.get("content-type", "").lower():
                    continue
                soup = BeautifulSoup(page.text, "html.parser")
                for node in soup(["script", "style", "svg", "nav", "footer", "noscript", "iframe"]):
                    node.decompose()
                text = trafilatura.extract(str(soup), include_links=True, favor_precision=True) or soup.get_text("\n", strip=True)
                if len(text.strip()) < 120:
                    continue
                links = [{"url": a["href"], "text": a.get_text(" ", strip=True)} for a in soup.find_all("a", href=True)]
                pages.append({"url": url, "title": soup.title.get_text(" ", strip=True) if soup.title else "",
                              "text": text[:8000], "emails": [], "links": links, "external": True})
            except Exception:
                continue
        self._cache[query] = pages
        return pages
