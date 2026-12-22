from agent.confidence_scorer import score

def test_score_in_range():
    assert 0 <= score({"overview":"One. Two.","target_audience":["dev"],"contact_emails":[],"leadership":[]},[{"url":"https://example.com"}]) <= 1

def test_requires_two_sentences():
    assert score({"overview":"One sentence","target_audience":[],"contact_emails":[],"leadership":[]},[{"url":"https://example.com"}]) == .05
