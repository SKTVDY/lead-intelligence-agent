from agent.content_extractor import extract_content

def test_extract_removes_script_and_finds_email():
    result=extract_content('<html><title>A</title><script>evil()</script><main><h1>Hello</h1><p>Contact hi@example.com</p></main></html>','https://a.com')
    assert "Hello" in result["text"] and "evil" not in result["text"] and "hi@example.com" in result["emails"]
