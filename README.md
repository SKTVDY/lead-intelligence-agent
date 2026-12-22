# Autonomous Lead Intelligence Agent

A Python application with both a command line interface and an optional Streamlit web UI. It visits public company pages with Chromium, extracts focused text, and uses Groq to produce sourced company intelligence. If Groq reaches its rate limit after retries, optional Gemini fallback can retry that extraction. The three assessment targets are `postman.com`, `supabase.com`, and `vapi.ai`.

## What it does

- Accepts domains on the command line or from a newline separated file, normalizes them, and removes duplicates.
- Uses Playwright Chromium to render a homepage and selected high relevance internal pages.
- Removes scripts, styles, SVG, navigation, and footer markup before text extraction. Raw HTML is never sent to the model.
- Calls Groq first, requesting JSON and validating the result with Pydantic. Gemini fallback is used only after a Groq rate-limit error and only when enabled.
- Checks every returned email and leadership name against the text at its cited first party page; rejects unsupported citations and LinkedIn claims.
- Supports individual portfolio pages as well as companies, with verified public professional email, phone, broad location, and LinkedIn fields.
- Calculates confidence in Python and reports per-domain status and errors.
- Writes JSON, CSV, an execution summary, and logs.
- Provides an optional browser-based UI while keeping the CLI available.

## Architecture

```mermaid
flowchart TD
  A[CLI domains] --> B[Normalize and deduplicate]
  B --> C[Playwright Chromium]
  C --> D[Rank internal links]
  D --> E[Clean text and retain source URLs]
  E --> F[Groq JSON extraction]
  F -->|rate limit and fallback enabled| F2[Gemini JSON extraction]
  F --> G[Pydantic validation]
  F2 --> G
  G --> H[Verify claims against pages]
  H --> I[Python confidence score]
  I --> J[JSON / CSV / execution summary]
```

## Requirements and installation

Python 3.13 or newer is required. On Windows PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install chromium
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Set `GROQ_API_KEY` in `.env`; Groq is the primary provider and API keys are never written to output or logs. The default model is `openai/gpt-oss-20b`, configurable with `GROQ_MODEL`. The assignment requires Groq only, so `.env.example` keeps Gemini fallback disabled. For local fallback use, set a fresh `GEMINI_API_KEY`, `GEMINI_MODEL`, and `ENABLE_GEMINI_FALLBACK=true` in private `.env`. Gemini is called only when Groq exhausts retries with a rate-limit error. Disable it for assignment submission with `--no-gemini-fallback`. Tavily search is enabled by default when a key exists, but queries only when the first-party crawl lacks leadership or LinkedIn details. Turn it off with `ENABLE_SEARCH=false` or uncheck the search box in the UI. Never put keys into source code or publish `.env`.

## Run

```powershell
python main.py --domains postman.com supabase.com vapi.ai
python main.py --input companies.txt
python main.py --domains postman.com --max-pages 8
python main.py --domains postman.com --force-refresh
python main.py --domains postman.com --no-cache
python main.py --domains postman.com --no-search
python main.py --domains postman.com --no-gemini-fallback
python -m streamlit run ui.py
```

The UI opens in your browser. Enter domains, choose a page limit, choose whether to use Tavily search and Gemini fallback, and select **Research companies**. It displays results and sources and provides JSON and CSV download buttons. It uses the same pipeline as the CLI.

Outputs are written to `outputs/output.json`, `outputs/output.csv`, and `outputs/execution_summary.json`; logs go to `logs/execution.log`. JSON and CSV keep results across runs: a newly searched domain is appended, and searching a domain already present replaces its older record. The execution summary describes only the latest run. Nested CSV values are JSON-encoded cells. Each domain is isolated so an inaccessible website does not prevent other result records from being written.

## Confidence formula

The score is a deterministic weighted sum, clamped to `[0,1]`: overview (25%; full credit only when exactly two sentences), audience (20%; up to two entries), public contact channel (20%; verified email and/or public professional phone), leadership for companies or verified LinkedIn profile for individuals (20%), and first-party source coverage (15%; up to three successfully extracted pages). Missing public information lowers completeness but is not treated as evidence of company quality. It is not a probability of truth.

## Source verification and limitations

All claims must cite retrieved pages. First-party pages are primary evidence; Tavily may add fetched pages from its trusted-host allowlist when enabled. Emails must occur in cited page text; leadership names must occur there too. Leadership names attributed in customer testimonial contexts are discarded. LinkedIn URLs are retained only when the URL appears in fetched page links or text. LLM supplied `sources` are restricted to retrieved pages. `success` means the run completed without crawl errors and produced a company or individual name, a two-sentence overview, and a target audience. Missing contact points, leadership, or LinkedIn details remain listed in `missing_information` when they are not discoverable; they do not alone make a run partial. `partial_success` indicates crawl errors or missing core summary fields, and `failed` indicates processing could not produce a usable result. This conservative rule can omit real facts present only in external sources. Website access varies: bot blocks, robots policies, timeouts, dynamic interactions, and page layouts may limit results. The crawler does not bypass authentication, CAPTCHA, or access controls.

Validated results are cached under `.cache/` against a SHA-256 digest of extracted page text; domain results are reused only when a fresh crawl produces the same content. `--force-refresh` skips reuse and `--no-cache` disables it. LLM evidence is capped by `MAX_LLM_CONTENT_CHARS` (default 24,000 characters) to reduce oversized requests. Tavily performs targeted searches for missing company leadership/LinkedIn facts or, for individual portfolio pages, missing public contact and profile details. It only uses fetched public pages; snippets alone are not treated as proof. Street/home addresses and private phone numbers are not collected. Gemini fallback runs after Groq rate-limit errors, including Groq 413 token-per-minute limit errors. Provider usage is recorded when available; no price is guessed.

## Tests

```powershell
python -m pytest -q
```

Tests cover schemas, URL normalization, content cleanup, source verification, and confidence bounds without making paid API calls.

## Submission walkthrough script (2–3 minutes)

1. Show the folder layout and explain the browser, extraction, model, verification, and scoring modules.
2. Show `.env.example` and explain that the actual key stays in ignored `.env` (do not show the key).
3. Run `python main.py --domains postman.com supabase.com vapi.ai` and describe the page count, API usage, and any access errors honestly.
4. Open `outputs/output.json`, show source URLs, missing information, status, and confidence.
5. Run `python -m pytest -q` and close with one current limitation and how it could be extended.

## Publishing checklist

- Review generated output and logs for accuracy and accidental sensitive data.
- Confirm `.env` is ignored and never stage it.
- Push the repository to GitHub and include its URL in the application.
- Record a short walkthrough using actual run output.
- Include your LinkedIn URL and your truthful answer to the assignment's project delivery screening question in the submission email.
