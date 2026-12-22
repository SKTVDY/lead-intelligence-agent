import re
from urllib.parse import urlparse

def normalize_domain(value: str) -> str:
    raw = value.strip()
    if not raw: raise ValueError("empty domain")
    parsed = urlparse(raw if "://" in raw else "https://" + raw)
    host = (parsed.hostname or "").lower().rstrip(".")
    if not host or "." not in host or not re.fullmatch(r"[a-z0-9.-]+", host): raise ValueError(f"invalid domain: {value}")
    if host.startswith(".") or ".." in host: raise ValueError(f"invalid domain: {value}")
    return host[4:] if host.startswith("www.") else host
