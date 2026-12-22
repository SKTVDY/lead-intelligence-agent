import pytest
from pydantic import ValidationError
from models.schemas import CompanyIntelligence

def test_confidence_bounds():
    with pytest.raises(ValidationError): CompanyIntelligence(domain="a.com", confidence_score=1.2)

def test_email_validation():
    with pytest.raises(ValidationError): CompanyIntelligence(domain="a.com", contact_emails=[{"email":"bad","source_url":"https://a.com"}])
