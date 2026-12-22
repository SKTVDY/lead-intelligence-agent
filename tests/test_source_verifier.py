from agent.source_verifier import verify

def test_verifies_email_members_and_linkedin():
    url="https://example.com/team"
    data={"contact_emails":[{"email":"hi@example.com","source_url":url}],"leadership":[{"name":"Jane Doe","source_url":url,"linkedin_url":"https://linkedin.com/in/jane"}],"sources":[{"url":url}]}
    out=verify(data,[{"url":url,"text":"Jane Doe hi@example.com"}])
    assert len(out["contact_emails"])==1 and len(out["leadership"])==1 and out["leadership"][0]["linkedin_url"] is None

def test_drops_customer_testimonial_attributions():
    url="https://vapi.ai"
    data={"leadership":[{"name":"Jason Mitura","role":"VP of Software Development","source_url":url}],"sources":[]}
    page={"url":url,"text":"We went from zero to production in two weeks. Jason Mitura VP of Software Development"}
    assert verify(data,[page])["leadership"] == []
