import argparse, asyncio, csv, json, logging, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from agent.browser_agent import crawl
from agent.confidence_scorer import score
from agent.source_verifier import verify
from config import settings
from models.schemas import CompanyIntelligence
from services.groq_service import GroqService
from services.extraction_service import ExtractionService
from services.cache_service import CacheService
from services.tavily_service import TavilyService
from utils.logger import configure
from utils.url_utils import normalize_domain

def process_one(domain: str, args, llm: GroqService, cache: CacheService | None, tavily: TavilyService | None) -> tuple[dict, float]:
    started = time.monotonic(); errors = []
    try:
        pages, errors = asyncio.run(crawl(domain, args.max_pages or settings.max_pages, settings.timeout*1000, settings.retries))
        if not pages:
            missing = ["company or individual name", "overview", "target audience", "public contact email", "public phone", "broad public location", "LinkedIn profile"]
            status = "blocked" if any("403" in e or "429" in e for e in errors) else "failed"
            return CompanyIntelligence(domain=domain, processing_status=status, missing_information=missing, errors=errors or ["No accessible pages found"]).model_dump(mode="json"), time.monotonic()-started
        content_hash = CacheService.digest(pages)
        cached = cache.get(domain, content_hash) if cache and not args.force_refresh else None
        if cached is not None:
            logging.info("Using unchanged cached result for %s", domain)
            return cached, time.monotonic()-started
        raw = llm.extract(domain, pages)
        entity_type = raw.get("entity_type", "unknown")
        if entity_type == "individual":
            missing_search_fields = []
            if not raw.get("contact_emails"): missing_search_fields.append("email")
            if not raw.get("phone_numbers"): missing_search_fields.append("public phone")
            if not raw.get("locations"): missing_search_fields.append("broad public location")
            if not raw.get("linkedin_profiles"): missing_search_fields.append("LinkedIn profile")
            needs_external = bool(missing_search_fields)
        else:
            missing_search_fields = []
            if not raw.get("leadership"): missing_search_fields.append("leadership")
            if not any(member.get("linkedin_url") for member in raw.get("leadership", [])): missing_search_fields.append("LinkedIn profile")
            needs_external = bool(missing_search_fields)
        if tavily and needs_external:
            external_pages = tavily.search_pages(domain, raw.get("company_name") or domain, entity_type, missing_search_fields)
            if external_pages:
                pages.extend(external_pages)
                raw = llm.extract(domain, pages)
        raw = verify(raw, pages)
        raw.update(domain=domain, confidence_score=score(raw, pages), processing_status="success" if not errors else "partial_success", errors=errors)
        missing = list(raw.get("missing_information", []))
        aliases = {
            "name": ("name", "company name", "individual name"),
            "overview": ("overview", "company overview"),
            "audience": ("audience", "icp", "target audience"),
            "email": ("email", "contact"),
            "phone": ("phone", "telephone"),
            "location": ("location", "address"),
            "linkedin": ("linkedin", "linked in", "profile url"),
            "leadership": ("leadership", "founder", "team member"),
        }
        canonical = []
        for item in missing:
            lower = str(item).lower()
            matched = next((key for key, terms in aliases.items() if any(term in lower for term in terms)), None)
            if matched:
                continue
            canonical.append(str(item))
        if not raw.get("company_name"): canonical.append("company or individual name")
        if not raw.get("overview"): canonical.append("overview")
        if not raw.get("target_audience"): canonical.append("target audience")
        if not raw.get("contact_emails"): canonical.append("public contact emails")
        if not raw.get("phone_numbers"): canonical.append("public professional phone number")
        if not raw.get("locations"): canonical.append("broad public location")
        if not raw.get("linkedin_profiles") and not any(member.get("linkedin_url") for member in raw.get("leadership", [])):
            canonical.append("LinkedIn profile")
        if raw.get("entity_type") == "individual":
            canonical = [item for item in canonical if "leadership" not in item.lower()]
            raw["leadership"] = []
        elif not raw.get("leadership"):
            canonical.append("leadership members")
        raw["missing_information"] = list(dict.fromkeys(canonical))
        # Assignment status reflects completion of the required company
        # summary fields. Contact points, leadership and LinkedIn are reported
        # when discoverable; absent public details remain in
        # missing_information without turning an otherwise complete run into
        # a partial success. Crawl issues still produce partial_success above.
        required_fields_missing = not raw.get("company_name") or not raw.get("overview") or not raw.get("target_audience")
        if required_fields_missing: raw["processing_status"] = "partial_success"
        result = CompanyIntelligence.model_validate(raw).model_dump(mode="json")
        if cache: cache.set(domain, content_hash, result)
        return result, time.monotonic()-started
    except Exception as exc:
        logging.exception("Failed processing %s", domain)
        missing = ["company or individual name", "overview", "target audience", "public contact emails", "public professional phone number", "broad public location", "LinkedIn profile", "leadership members"]
        return CompanyIntelligence(domain=domain, processing_status="failed", missing_information=missing, errors=errors+[f"{type(exc).__name__}: {str(exc)[:300]}"]).model_dump(mode="json"), time.monotonic()-started

def _merge_results(new_results: list[dict]) -> list[dict]:
    path = Path("outputs/output.json")
    try:
        existing = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        if not isinstance(existing, list): existing = []
    except (OSError, ValueError):
        logging.warning("Existing output.json could not be read; starting a new result list")
        existing = []
    merged = []
    indexes = {}
    for record in existing:
        try:
            normalized = CompanyIntelligence.model_validate(record).model_dump(mode="json")
        except Exception:
            continue
        key = normalized["domain"].lower().removeprefix("www.")
        if key in indexes:
            merged[indexes[key]] = normalized
        else:
            indexes[key] = len(merged)
            merged.append(normalized)
    for record in new_results:
        normalized = CompanyIntelligence.model_validate(record).model_dump(mode="json")
        key = normalized["domain"].lower().removeprefix("www.")
        if key in indexes:
            merged[indexes[key]] = normalized
        else:
            indexes[key] = len(merged)
            merged.append(normalized)
    return merged

def execute_domains(raw_domains: list[str], max_pages: int | None = None, force_refresh: bool = False, no_cache: bool = False, enable_search: bool | None = None, enable_gemini_fallback: bool | None = None):
    """Run the shared pipeline for the CLI or the optional web UI."""
    configure()
    domains=[]
    for item in raw_domains:
        if not item.strip() or item.strip().startswith("#"): continue
        try:
            domain=normalize_domain(item)
            if domain not in domains: domains.append(domain)
        except ValueError as e: logging.error("%s",e)
    if not domains: raise ValueError("No valid company domains were provided")
    results=[]; durations={}; total_started=time.monotonic()
    try:
        groq = GroqService(settings.groq_api_key, settings.groq_model, settings.max_llm_content_chars)
        fallback_requested = settings.enable_gemini_fallback if enable_gemini_fallback is None else enable_gemini_fallback
        fallback_enabled = fallback_requested and bool(settings.gemini_api_key)
        if fallback_requested and not settings.gemini_api_key:
            logging.warning("Gemini fallback was requested but GEMINI_API_KEY is empty; fallback is disabled")
        llm = ExtractionService(groq, settings.gemini_api_key, settings.gemini_model, fallback_enabled, settings.max_llm_content_chars)
    except Exception as e:
        logging.error("LLM setup: %s",e); llm=None
    if llm:
        cache = CacheService() if settings.cache_enabled and not no_cache else None
        search_enabled = settings.enable_search if enable_search is None else enable_search
        tavily = TavilyService(settings.tavily_api_key) if search_enabled and settings.tavily_api_key else None
        args=type("RunOptions", (), {"max_pages":max_pages,"force_refresh":force_refresh})()
        def run_domain(domain):
            logging.info("Processing %s",domain)
            return process_one(domain,args,llm,cache,tavily)
        with ThreadPoolExecutor(max_workers=max(1, settings.concurrency)) as pool:
            for domain, (result, duration) in zip(domains, pool.map(run_domain, domains)):
                results.append(result); durations[domain]=round(duration,2)
    else:
        tavily=None
        results=[CompanyIntelligence(domain=d,errors=["GROQ_API_KEY is missing or invalid"],processing_status="failed").model_dump(mode="json") for d in domains]
    Path("outputs").mkdir(exist_ok=True)
    stored_results = _merge_results(results)
    Path("outputs/output.json").write_text(json.dumps(stored_results,indent=2,ensure_ascii=False),encoding="utf-8")
    if stored_results:
        with open("outputs/output.csv","w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=list(stored_results[0])); writer.writeheader()
            for row in stored_results: writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in row.items()})
    usage=llm.usage if llm else {"input_tokens":0,"output_tokens":0,"requests":0}
    summary={"companies":len(results),"saved_records":len(stored_results),"success":sum(x["processing_status"]=="success" for x in results),"partial_success":sum(x["processing_status"]=="partial_success" for x in results),"failed":sum(x["processing_status"] in ("failed","blocked") for x in results),"total_execution_seconds":round(time.monotonic()-total_started,2),"duration_by_domain_seconds":durations,"groq_model":settings.groq_model,"gemini_model":settings.gemini_model,"gemini_fallback_enabled":bool(llm and llm.enable_gemini_fallback),"groq_usage":usage,"estimated_cost_usd":None,"tavily_queries":tavily.queries if llm and tavily else 0,"tavily_credits":None,"outputs":["outputs/output.json","outputs/output.csv","outputs/execution_summary.json","logs/execution.log"]}
    Path("outputs/execution_summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    return results, summary

def main():
    parser=argparse.ArgumentParser(description="Research public company websites into sourced lead intelligence")
    group=parser.add_mutually_exclusive_group(required=True); group.add_argument("--domains", nargs="+"); group.add_argument("--input")
    parser.add_argument("--max-pages", type=int); parser.add_argument("--force-refresh", action="store_true"); parser.add_argument("--no-cache", action="store_true"); parser.add_argument("--no-search", action="store_true"); parser.add_argument("--no-gemini-fallback", action="store_true")
    args=parser.parse_args()
    raw=args.domains if args.domains else Path(args.input).read_text(encoding="utf-8").splitlines()
    try:
        _, summary=execute_domains(raw,args.max_pages,args.force_refresh,args.no_cache,enable_search=False if args.no_search else None,enable_gemini_fallback=False if args.no_gemini_fallback else None)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(summary,indent=2))

if __name__=="__main__": main()
