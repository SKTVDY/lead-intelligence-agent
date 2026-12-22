import pytest
from utils.url_utils import normalize_domain

def test_normalize(): assert normalize_domain("https://WWW.Example.com/path") == "example.com"
def test_invalid():
    with pytest.raises(ValueError): normalize_domain("not a domain")
