import asyncio
import urllib.robotparser
from urllib.request import urlopen
from urllib.parse import urljoin, urldefrag, urlparse
from playwright.async_api import async_playwright
from .content_extractor import extract_content
from .page_discovery import relevance

async def crawl(domain: str, max_pages: int = 10, timeout: int = 30000, retries: int = 2) -> tuple[list[dict], list[str]]:
    root = "https://" + domain
    pages, errors, seen = [], [], set()
    robots = urllib.robotparser.RobotFileParser()
    robots.set_url(root + "/robots.txt")
    try:
        with urlopen(root + "/robots.txt", timeout=min(timeout/1000, 10)) as response:
            robots.parse(response.read().decode("utf-8", errors="replace").splitlines())
    except Exception:
        # An unavailable robots.txt does not grant bypass rights; use the standard permissive parser default.
        robots.parse([])
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(ignore_https_errors=True)
        page = await context.new_page()
        queue = [root]
        while queue and len(pages) < max_pages:
            url = urldefrag(queue.pop(0))[0].rstrip("/") or root
            if url in seen: continue
            seen.add(url)
            if not robots.can_fetch("*", url):
                errors.append(f"{url}: disallowed by robots.txt"); continue
            response = None
            for attempt in range(retries + 1):
                try:
                    response = await page.goto(url, wait_until="domcontentloaded", timeout=timeout)
                    await page.wait_for_timeout(600)
                    break
                except Exception as e:
                    if attempt == retries: errors.append(f"{url}: {type(e).__name__}: {str(e)[:180]}")
            if not response: continue
            if response.status >= 400:
                errors.append(f"{url}: HTTP {response.status}"); continue
            html = await page.content()
            record = extract_content(html, url)
            if len(record["text"]) < 80:
                errors.append(f"{url}: page contained little extractable text"); continue
            pages.append(record)
            if len(pages) == 1:
                candidates = []
                for item in record["links"]:
                    absolute = urldefrag(urljoin(url, item["url"]))[0]
                    parsed = urlparse(absolute)
                    if parsed.scheme in ("http", "https") and parsed.hostname and (parsed.hostname == urlparse(root).hostname or parsed.hostname.endswith("." + domain)):
                        score = relevance(absolute, item["text"])
                        if score: candidates.append((score, absolute))
                queue.extend(u for _, u in sorted(set(candidates), reverse=True))
        await browser.close()
    return pages, errors
