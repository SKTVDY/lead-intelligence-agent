"""Build compact text-only evidence blocks while retaining each source URL."""

def format_evidence(pages: list[dict], max_chars: int = 24000) -> str:
    if not pages:
        return ""
    blocks = []
    remaining = max_chars
    for index, page in enumerate(pages):
        header = f"SOURCE: {page['url']}\nTITLE: {page.get('title', '')}\nTEXT:\n"
        slots = len(pages) - index
        text_budget = max(0, (remaining - len(header)) // slots)
        if text_budget <= 0:
            break
        text = page.get("text", "")[:text_budget]
        block = header + text
        blocks.append(block)
        remaining -= len(block) + 2
        if remaining <= 0:
            break
    return "\n\n".join(blocks)
