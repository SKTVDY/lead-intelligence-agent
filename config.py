"""Environment-backed configuration for the lead intelligence agent."""
from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    enable_gemini_fallback: bool = os.getenv("ENABLE_GEMINI_FALLBACK", "false").lower() == "true"
    tavily_api_key: str = os.getenv("TAVILY_API_KEY", "")
    enable_search: bool = os.getenv("ENABLE_SEARCH", "true").lower() == "true"
    max_pages: int = int(os.getenv("MAX_PAGES_PER_DOMAIN", "10"))
    timeout: int = int(os.getenv("REQUEST_TIMEOUT", "30"))
    retries: int = int(os.getenv("MAX_RETRIES", "3"))
    concurrency: int = int(os.getenv("MAX_CONCURRENT_DOMAINS", "2"))
    max_llm_content_chars: int = int(os.getenv("MAX_LLM_CONTENT_CHARS", "24000"))
    cache_enabled: bool = os.getenv("ENABLE_CACHE", "true").lower() == "true"
    cost_tracking: bool = os.getenv("ENABLE_COST_TRACKING", "true").lower() == "true"

settings = Settings()
