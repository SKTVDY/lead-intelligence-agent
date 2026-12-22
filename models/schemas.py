from typing import Literal, Optional
from urllib.parse import urlparse
from pydantic import BaseModel, Field, HttpUrl, field_validator

class ContactEmail(BaseModel):
    email: str
    source_url: str
    context: Optional[str] = None

    @field_validator("source_url")
    @classmethod
    def valid_source_url(cls, v):
        parsed = urlparse(v)
        if parsed.scheme not in ("http", "https") or not parsed.netloc: raise ValueError("source_url must be an HTTP URL")
        return v

    @field_validator("email")
    @classmethod
    def valid_email(cls, v):
        import re
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", v): raise ValueError("invalid email")
        return v

class LeadershipMember(BaseModel):
    name: str
    role: Optional[str] = None
    linkedin_url: Optional[str] = None
    source_url: str

    @field_validator("source_url")
    @classmethod
    def valid_source_url(cls, v):
        parsed = urlparse(v)
        if parsed.scheme not in ("http", "https") or not parsed.netloc: raise ValueError("source_url must be an HTTP URL")
        return v

    @field_validator("linkedin_url")
    @classmethod
    def valid_linkedin_url(cls, v):
        if v is not None:
            parsed = urlparse(v)
            host = (parsed.hostname or "").lower()
            if parsed.scheme not in ("http", "https") or (host != "linkedin.com" and not host.endswith(".linkedin.com")):
                raise ValueError("linkedin_url must point to LinkedIn")
        return v

class PublicPhone(BaseModel):
    phone_number: str
    source_url: str
    context: Optional[str] = None

    @field_validator("source_url")
    @classmethod
    def valid_source_url(cls, v):
        parsed = urlparse(v)
        if parsed.scheme not in ("http", "https") or not parsed.netloc: raise ValueError("source_url must be an HTTP URL")
        return v

    @field_validator("phone_number")
    @classmethod
    def valid_phone(cls, v):
        digits = "".join(ch for ch in v if ch.isdigit())
        if len(digits) < 7 or len(digits) > 15: raise ValueError("phone number must contain 7 to 15 digits")
        return v

class PublicLocation(BaseModel):
    location: str
    source_url: str
    context: Optional[str] = None

    @field_validator("source_url")
    @classmethod
    def valid_source_url(cls, v):
        parsed = urlparse(v)
        if parsed.scheme not in ("http", "https") or not parsed.netloc: raise ValueError("source_url must be an HTTP URL")
        return v

class LinkedInProfile(BaseModel):
    name: Optional[str] = None
    url: str
    source_url: str

    @field_validator("url")
    @classmethod
    def valid_linkedin_url(cls, v):
        parsed = urlparse(v)
        host = (parsed.hostname or "").lower()
        if parsed.scheme not in ("http", "https") or (host != "linkedin.com" and not host.endswith(".linkedin.com")):
            raise ValueError("profile URL must point to LinkedIn")
        return v

    @field_validator("source_url")
    @classmethod
    def valid_source_url(cls, v):
        parsed = urlparse(v)
        if parsed.scheme not in ("http", "https") or not parsed.netloc: raise ValueError("source_url must be an HTTP URL")
        return v

class SourceReference(BaseModel):
    url: str
    information_type: str

    @field_validator("url")
    @classmethod
    def valid_url(cls, v):
        parsed = urlparse(v)
        if parsed.scheme not in ("http", "https") or not parsed.netloc: raise ValueError("source URL must be HTTP")
        return v

class ExtractionPayload(BaseModel):
    """Fields the language model may extract; confidence and status stay in Python."""
    company_name: Optional[str] = None
    entity_type: Literal["company", "individual", "unknown"] = "unknown"
    overview: str = ""
    target_audience: list[str] = Field(default_factory=list)
    contact_emails: list[ContactEmail] = Field(default_factory=list)
    leadership: list[LeadershipMember] = Field(default_factory=list)
    phone_numbers: list[PublicPhone] = Field(default_factory=list)
    locations: list[PublicLocation] = Field(default_factory=list)
    linkedin_profiles: list[LinkedInProfile] = Field(default_factory=list)
    sources: list[SourceReference] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)

    @field_validator("overview")
    @classmethod
    def exactly_two_sentences(cls, v):
        sentences = [part for part in v.split(".") if part.strip()]
        if v and len(sentences) != 2: raise ValueError("overview must contain exactly two sentences")
        return v

class CompanyIntelligence(BaseModel):
    domain: str
    company_name: Optional[str] = None
    entity_type: Literal["company", "individual", "unknown"] = "unknown"
    overview: str = ""
    target_audience: list[str] = Field(default_factory=list)
    contact_emails: list[ContactEmail] = Field(default_factory=list)
    leadership: list[LeadershipMember] = Field(default_factory=list)
    phone_numbers: list[PublicPhone] = Field(default_factory=list)
    locations: list[PublicLocation] = Field(default_factory=list)
    linkedin_profiles: list[LinkedInProfile] = Field(default_factory=list)
    confidence_score: float = 0.0
    sources: list[SourceReference] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    processing_status: str = "failed"
    errors: list[str] = Field(default_factory=list)

    @field_validator("confidence_score")
    @classmethod
    def confidence_range(cls, v):
        if not 0 <= v <= 1: raise ValueError("confidence_score must be between 0 and 1")
        return v

    @field_validator("overview")
    @classmethod
    def exactly_two_sentences(cls, v):
        sentences = [part for part in v.split(".") if part.strip()]
        if v and len(sentences) != 2: raise ValueError("overview must contain exactly two sentences")
        return v
