import re
from urllib.parse import urlparse

def verify(data: dict, pages: list[dict]) -> dict:
    source_text = {p["url"]: (p["text"] + " " + " ".join(str(link.get("url", "")) for link in p.get("links", []))).lower() for p in pages}
    page_urls = set(source_text)
    emails = []
    for item in data.get("contact_emails", []):
        address, url = item.get("email", ""), item.get("source_url", "")
        if url in page_urls and re.search(r"(?<![\w.+-])" + re.escape(address.lower()) + r"(?![\w.-])", source_text[url]): emails.append(item)
    members = []
    for item in data.get("leadership", []):
        url, name = item.get("source_url", ""), item.get("name", "")
        linkedin = item.get("linkedin_url")
        if url in page_urls and name and name.lower() in source_text[url]:
            # Customer quotes often contain names and senior titles. Those do not
            # establish employment at the researched company.
            lowered_path = urlparse(url).path.lower()
            pos = source_text[url].find(name.lower())
            context = source_text[url][max(0, pos-500):pos+500]
            testimonial_markers = ("my biggest regret", "we went from", "our customers", "trusted at enterprise", "csat", "customer story")
            if "/customers/" in lowered_path or any(marker in context for marker in testimonial_markers):
                continue
            if linkedin and urlparse(linkedin).hostname not in ("linkedin.com", "www.linkedin.com"): item["linkedin_url"] = None
            elif linkedin and "linkedin.com/" not in source_text[url]: item["linkedin_url"] = None
            members.append(item)
    phones = []
    for item in data.get("phone_numbers", []):
        url, number = item.get("source_url", ""), item.get("phone_number", "")
        if url not in page_urls: continue
        digits = "".join(ch for ch in number if ch.isdigit())
        candidates = re.findall(r"\+?\d[\d\s().-]{5,}\d", source_text[url])
        if len(digits) >= 7 and any("".join(ch for ch in candidate if ch.isdigit()) == digits for candidate in candidates):
            phones.append(item)
    locations = [item for item in data.get("locations", [])
                 if item.get("source_url") in page_urls and item.get("location", "").lower() in source_text[item["source_url"]]]
    profiles = [item for item in data.get("linkedin_profiles", [])
                if item.get("source_url") in page_urls and item.get("url", "").lower() in source_text[item["source_url"]]]
    data["contact_emails"], data["leadership"] = emails, members
    data["phone_numbers"], data["locations"], data["linkedin_profiles"] = phones, locations, profiles
    data["sources"] = [s for s in data.get("sources", []) if s.get("url") in page_urls]
    if not members:
        data["sources"] = [
            source for source in data["sources"]
            if not any(term in source.get("information_type", "").lower() for term in ("leadership", "founder", "team member", "linkedin"))
        ]
    return data
