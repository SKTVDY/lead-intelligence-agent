from urllib.parse import urlparse

KEYWORDS = {"about": 5, "company": 5, "team": 6, "leadership": 8, "founder": 8, "contact": 6, "pricing": 4, "solution": 4, "customer": 4, "product": 5, "portfolio": 7, "resume": 7, "cv": 6, "github": 6, "linkedin": 6, "project": 4}

def relevance(url: str, text: str = "") -> int:
    haystack = (urlparse(url).path + " " + text).lower()
    return sum(weight for key, weight in KEYWORDS.items() if key in haystack)

def same_site(candidate: str, root: str) -> bool:
    a, b = urlparse(candidate).hostname, urlparse(root).hostname
    return bool(a and b and (a == b or a.endswith("." + b) or b.endswith("." + a)))
