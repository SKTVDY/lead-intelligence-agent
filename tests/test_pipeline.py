from types import SimpleNamespace
from main import process_one

def test_failed_domain_is_isolated(monkeypatch):
    async def broken_crawl(*args, **kwargs): raise TimeoutError("site unavailable")
    monkeypatch.setattr("main.crawl", broken_crawl)
    result, _ = process_one("offline.example", SimpleNamespace(max_pages=1, force_refresh=False), object(), None, None)
    assert result["domain"] == "offline.example"
    assert result["processing_status"] == "failed"
    assert "TimeoutError" in result["errors"][0]
