"""Optional Streamlit interface for the lead intelligence pipeline."""
import json
from pathlib import Path

import streamlit as st

from config import settings
from main import execute_domains
from utils.url_utils import normalize_domain


st.set_page_config(page_title="Lead Intelligence Agent", page_icon="🔎", layout="wide")
st.title("Autonomous Lead Intelligence Agent")
st.write("Enter company website domains. The agent will research their public pages and show sourced results below.")

with st.sidebar:
    st.header("How this works")
    st.write("1. The browser reads public company pages.\n2. Groq organizes the extracted evidence.\n3. The agent checks citations and saves reports.")
    st.caption(f"Model: {settings.groq_model}")
    st.caption("API keys are read from the local .env file and are not displayed here.")
    st.warning("A Groq API key is required for extraction. Tavily search runs only when enabled and missing leadership or LinkedIn information triggers it.")

domain_text = st.text_area(
    "Company domains (one per line, or separated with commas)",
    value="postman.com\nsupabase.com\nvapi.ai",
    height=120,
    help="You can enter a domain such as example.com or a full website URL.",
)

left, right = st.columns(2)
with left:
    max_pages = st.number_input("Maximum pages per company", min_value=1, max_value=30, value=settings.max_pages, step=1)
with right:
    use_cache = st.checkbox("Reuse results when page content has not changed", value=settings.cache_enabled)

force_refresh = st.checkbox("Force a fresh Groq extraction", value=False,
                            help="This skips a matching cached result. The browser still performs a fresh crawl.")
search_available = bool(settings.tavily_api_key)
search_enabled = st.checkbox(
    "Use Tavily external search when leadership or LinkedIn details are missing",
    value=settings.enable_search and search_available,
    disabled=not search_available,
    help="Search is only used when the company website does not provide enough leadership or LinkedIn evidence.",
)
if not search_available:
    st.info("Add TAVILY_API_KEY to .env to use external search. The search option is unavailable until a key is configured.")
elif search_enabled:
    st.success("Tavily search is enabled. It will run only when leadership or LinkedIn evidence is missing.")

gemini_key_available = bool(settings.gemini_api_key)
gemini_fallback_enabled = st.checkbox(
    "Use Gemini only if Groq reports a rate limit",
    value=settings.enable_gemini_fallback and gemini_key_available,
    disabled=not gemini_key_available,
    help="Gemini is called only after Groq's rate-limit retries are exhausted.",
)
if not gemini_key_available:
    st.info("Gemini fallback needs GEMINI_API_KEY in .env. The key previously shared in chat should be rotated before adding a new one.")

if st.button("Research companies", type="primary", use_container_width=True):
    raw_domains = [item.strip() for line in domain_text.splitlines() for item in line.split(",") if item.strip()]
    valid_domains, invalid_domains = [], []
    for item in raw_domains:
        try:
            normalized = normalize_domain(item)
            if normalized not in valid_domains:
                valid_domains.append(normalized)
        except ValueError:
            invalid_domains.append(item)

    if invalid_domains:
        st.warning("These inputs were skipped because they do not look like valid domains: " + ", ".join(invalid_domains))
    if not valid_domains:
        st.error("Enter at least one valid company domain.")
    else:
        try:
            with st.spinner(f"Researching {len(valid_domains)} compan{'y' if len(valid_domains) == 1 else 'ies'}… This can take a few minutes."):
                records, summary = execute_domains(
                    valid_domains,
                    max_pages=int(max_pages),
                    force_refresh=force_refresh,
                    no_cache=not use_cache,
                    enable_search=search_enabled,
                    enable_gemini_fallback=gemini_fallback_enabled,
                )
            st.session_state["lead_results"] = records
            st.session_state["lead_summary"] = summary
            st.success("Research finished. Review each result and its sources below.")
        except Exception as error:
            st.error(f"The run could not be completed: {type(error).__name__}: {error}")

records = st.session_state.get("lead_results", [])
summary = st.session_state.get("lead_summary", {})

if records:
    st.subheader("Run summary")
    metrics = st.columns(4)
    metrics[0].metric("Companies", summary.get("companies", len(records)))
    metrics[1].metric("Complete", summary.get("success", 0))
    metrics[2].metric("Partial", summary.get("partial_success", 0))
    metrics[3].metric("Failed", summary.get("failed", 0))

    usage = summary.get("groq_usage", {})
    st.caption(
        f"Runtime: {summary.get('total_execution_seconds', 0)} seconds · "
        f"Groq requests: {usage.get('groq_requests', usage.get('requests', 0))} · "
        f"Gemini fallback requests: {usage.get('gemini_requests', 0)} · "
        f"Tokens: {usage.get('input_tokens', 0)} input / {usage.get('output_tokens', 0)} output · "
        f"Tavily queries: {summary.get('tavily_queries', 0)}"
    )

    st.subheader("Company results")
    st.dataframe(
        [{"Domain": row["domain"], "Name": row.get("company_name"), "Type": row.get("entity_type", "unknown"),
          "Status": row["processing_status"], "Confidence": f"{row['confidence_score']:.0%}",
          "Emails": len(row.get("contact_emails", [])), "Phones": len(row.get("phone_numbers", [])),
          "LinkedIn profiles": len(row.get("linkedin_profiles", [])), "Leadership": len(row.get("leadership", []))}
         for row in records],
        use_container_width=True,
        hide_index=True,
    )

    for row in records:
        with st.expander(f"{row.get('company_name') or row['domain']} — {row['processing_status']}"):
            st.write(row.get("overview") or "No supported company overview was found.")
            st.metric("Confidence score", f"{row['confidence_score']:.0%}")

            st.markdown("**Target audience**")
            if row.get("target_audience"):
                for audience in row["target_audience"]:
                    st.write(f"• {audience}")
            else:
                st.write("No supported audience information was found.")

            st.markdown("**Public contact emails**")
            if row.get("contact_emails"):
                for contact in row["contact_emails"]:
                    st.write(f"{contact['email']} — source: {contact['source_url']}")
            else:
                st.write("No verified public email was found.")

            st.markdown("**Public professional phone numbers**")
            if row.get("phone_numbers"):
                for phone in row["phone_numbers"]:
                    st.write(f"{phone['phone_number']} — source: {phone['source_url']}")
            else:
                st.write("No publicly listed professional phone number was verified.")

            st.markdown("**Public location**")
            if row.get("locations"):
                for location in row["locations"]:
                    st.write(f"{location['location']} — source: {location['source_url']}")
            else:
                st.write("No broad public city or region was verified.")

            st.markdown("**LinkedIn profiles**")
            if row.get("linkedin_profiles"):
                for profile in row["linkedin_profiles"]:
                    st.write(f"{profile.get('name') or 'Profile'}: {profile['url']} — source: {profile['source_url']}")
            else:
                st.write("No LinkedIn profile URL was verified.")

            st.markdown("**Leadership**")
            if row.get("entity_type") == "individual":
                st.write("Not applicable: this page represents an individual portfolio.")
            elif row.get("leadership"):
                for person in row["leadership"]:
                    role = f" — {person['role']}" if person.get("role") else ""
                    st.write(f"{person['name']}{role}")
                    st.write(f"Source: {person['source_url']}")
                    if person.get("linkedin_url"):
                        st.write(f"LinkedIn: {person['linkedin_url']}")
            else:
                st.write("No leadership members were verified from the retrieved pages.")

            st.markdown("**Sources**")
            if row.get("sources"):
                for source in row["sources"]:
                    st.write(f"{source['information_type']}: {source['url']}")
            else:
                st.write("No source pages were recorded.")

            if row.get("missing_information"):
                st.markdown("**Missing information**")
                st.write(", ".join(row["missing_information"]))
            if row.get("errors"):
                st.markdown("**Processing notes**")
                for problem in row["errors"]:
                    st.write(problem)

    json_path, csv_path = Path("outputs/output.json"), Path("outputs/output.csv")
    json_data = json_path.read_text(encoding="utf-8") if json_path.exists() else json.dumps(records, indent=2, ensure_ascii=False)
    csv_data = csv_path.read_text(encoding="utf-8") if csv_path.exists() else ""
    downloads = st.columns(2)
    downloads[0].download_button("Download JSON", json_data, "output.json", "application/json", use_container_width=True)
    downloads[1].download_button("Download CSV", csv_data, "output.csv", "text/csv", use_container_width=True)
    st.caption("Reports are also saved in the project's outputs/ folder. Detailed logs are in logs/execution.log.")
else:
    st.info("Enter one or more domains and select **Research companies** to begin.")
