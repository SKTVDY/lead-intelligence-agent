import re
from bs4 import BeautifulSoup
import trafilatura

def extract_content(html: str, url: str, limit: int = 12000) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    for node in soup(["script", "style", "svg", "nav", "footer", "noscript", "iframe"]): node.decompose()
    emails = set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", soup.get_text(" ")))
    links = []
    for a in soup.find_all("a", href=True):
        links.append({"url": a["href"], "text": " ".join(a.get_text(" ", strip=True).split())[:160]})
    text = trafilatura.extract(str(soup), include_links=True, include_tables=True, favor_precision=True) or soup.get_text("\n", strip=True)
    text = re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", text or "")).strip()
    return {"url": url, "title": soup.title.get_text(" ", strip=True) if soup.title else "", "text": text[:limit], "emails": sorted(emails), "links": links}
