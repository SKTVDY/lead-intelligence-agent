from agent.page_discovery import relevance, same_site

def test_team_page_ranks_above_generic_page():
    assert relevance("https://example.com/team", "Leadership") > relevance("https://example.com/legal", "Terms")

def test_same_site_rejects_unrelated_host():
    assert same_site("https://www.example.com/about", "https://example.com")
    assert not same_site("https://example.com.attacker.test", "https://example.com")
