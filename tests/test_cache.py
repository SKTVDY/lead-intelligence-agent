from services.cache_service import CacheService

def test_cache_requires_matching_content_hash(tmp_path):
    cache=CacheService(str(tmp_path))
    pages=[{"url":"https://example.com","text":"example"}]
    digest=cache.digest(pages)
    cache.set("example.com",digest,{"company_name":"Example"})
    assert cache.get("example.com",digest)=={"company_name":"Example"}
    assert cache.get("example.com","different") is None
