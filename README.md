# FundScope

**Discover research. Understand funding. Make informed decisions.**

FundScope is a live Research Funding & Innovation Intelligence Explorer built with Python and Streamlit on top of the public [OpenAlex REST API](https://help.openalex.org/api/). It turns raw scholarly and grant metadata into searchable cards, side-by-side comparisons, grounded visual analytics, and exportable Research Intelligence Briefs.

---

## 1. Problem Statement

Researchers, university students, startup founders, and innovation teams often struggle to quickly answer practical questions before starting a project or partnership:
- Which organizations have historically funded research in a specific domain?
- What publications and recorded grant awards exist for a topic, and who led them?
- How has research activity evolved over time, and which primary source records deserve deeper review?

Raw bibliographic and grant APIs return deeply nested JSON payloads (such as inverted-index abstracts, dehydrated entity stubs, and inconsistent funding fields) that are impractical for nontechnical users to inspect or compare directly.

## 2. Target Users

- **Academic & Applied Researchers** scanning prior funded work and key literature in a domain.
- **University Students & Lab Teams** identifying active labs, principal investigators, and open-access papers.
- **Startup Founders & R&D Leads** mapping historical public/foundation funding patterns before drafting proposals.
- **Innovation & Policy Analysts** compiling cited, source-linked research briefs for stakeholders.

## 3. Main Features

- **Live Research Discovery (`/works`, `/awards`, `/funders`):** Search by topic, select record types, and apply optional year filters with bounded keyless requests.
- **Funding Intelligence:** Inspect recorded research awards with funder names, amounts (grouped strictly by native currency), award periods, principal investigators, and original source links.
- **Interactive Filtering, Sorting & Comparison:** Filter publications by Open Access status or topic, filter awards by funder or numeric amount, and compare selected records side-by-side.
- **Research Trends (Plotly):** Explore publication distribution by year, top research topics, top funders in the sample, and optional two-topic comparison—rendered only when the retrieved dataset is adequate.
- **Explainable Topic Match Indicator (0–100%):** Transparent heuristic combining title overlap, abstract/topic keyword hits, and relative API search rank. Clearly documented as an aid—not an official OpenAlex score or funding prediction.
- **Research Intelligence Brief & CSV Export:** Generate and copy a structured brief answering 6 core decision questions, or download as Markdown (`.md`), plain text (`.txt`), and CSV (`.csv`).
- **Graceful Failure Handling:** Clean user guidance for empty/whitespace inputs, gibberish queries, zero-result searches, timeouts, offline errors, HTTP 4xx, HTTP 429 rate limits, HTTP 5xx errors, malformed payloads, and missing/null fields—with zero Python tracebacks exposed.

## 4. Why This Problem Matters

Research discovery and grant intelligence are routinely siloed across opaque portals or raw JSON APIs. Making live public research and grant metadata legible, comparable, and auditable helps teams avoid redundant work, cite real primary sources, and ground decisions in verifiable records rather than guesswork.

## 5. Architecture Overview

FundScope separates HTTP transport, defensive parsing, domain/analytics logic, and Streamlit presentation into focused modules:

```text
FundScope/
├── app.py                        # Streamlit entry point, CSS theme, session state & routing
├── requirements.txt              # Runtime & test dependencies
├── README.md                     # Project overview, API details, setup, testing & limitations
├── DEMO.md                       # 2-minute live demonstration script
├── .streamlit/
│   └── config.toml               # Editorial light palette & typography defaults
├── src/
│   ├── api/
│   │   ├── openalex_client.py    # Keyless HTTP GET client, bounded retries, error mapping
│   │   └── response_parser.py    # Defensive parsers & inverted-index abstract reconstructor
│   ├── services/
│   │   ├── research_service.py   # Multi-endpoint discovery & explainable relevance scoring
│   │   ├── funding_service.py    # Award filtering, funder counts, currency-safe summaries
│   │   ├── analytics_service.py  # Dataset-grounded DataFrames & chart adequacy checks
│   │   └── report_service.py     # CSV (formula-safe) & Markdown/TXT Intelligence Brief
│   ├── components/
│   │   ├── sidebar.py            # Midnight-navy navigation, search context & API status
│   │   ├── search.py             # Search bar, topic pills, filters & friendly alerts
│   │   ├── result_cards.py       # Editorial cards for Works, Awards & Funders
│   │   ├── charts.py             # Plotly charts with editorial styling
│   │   └── report_view.py        # Side-by-side comparison & brief preview/export
│   └── utils/
│       ├── validators.py         # Query & year-range validation
│       └── formatting.py         # Currency, date period, HTML escaping & CSV sanitization
├── data/
│   └── test_cases.json           # Realistic fixtures & query validation test cases
└── tests/
    ├── test_validators.py        # Input & year-range validation tests
    ├── test_api_client.py        # Mocked HTTP status, timeout, connection & JSON error tests
    ├── test_response_parser.py   # Parsing, missing/null fields & malformed structure tests
    └── test_analytics.py         # Currency summaries, charts, CSV & brief generation tests
```

## 6. Live API Integration Details

- **Provider:** OpenAlex (`https://api.openalex.org`)
- **Official API Documentation:** [https://help.openalex.org/api/](https://help.openalex.org/api/)
- **Authentication:** Keyless public access using bounded queries (`per-page <= 25`, no deep cursor pagination) and Streamlit `@st.cache_data(ttl=600)` caching so UI reruns do not repeat API requests.
- **Transport:** `requests.Session` with explicit `12s` request timeout and bounded retries (up to 2 retries with short backoff on HTTP `429` or `5xx` only).

### Endpoints Used

| Endpoint | Purpose in FundScope | Selected Fields (`select=`) |
| :--- | :--- | :--- |
| `GET /works` | Research publications, citation counts, open access status, topics, and reconstructed abstracts | `id,doi,display_name,publication_year,publication_date,cited_by_count,type,authorships,primary_topic,topics,open_access,primary_location,funders,awards,abstract_inverted_index,relevance_score` |
| `GET /awards` | Recorded research grant awards, funders, amounts, currencies, periods, PIs, and source links | `id,display_name,description,funder_award_id,funder,amount,currency,amount_usd,start_date,end_date,start_year,end_year,lead_investigator,recipients,landing_page_url,doi,funded_outputs_count,funding_type,funder_scheme,primary_topic,relevance_score` |
| `GET /funders` | Funding organization profiles, countries, award counts, and linked work counts | `id,display_name,alternate_titles,country_code,description,homepage_url,awards_count,works_count,cited_by_count,summary_stats,relevance_score` |

## 7. Data Limitations & Assumptions

- **Recorded Grants vs. Open Calls:** OpenAlex `/awards` records represent historical or recorded grants, **not** currently open funding calls, RFPs, or guaranteed funding availability.
- **Bounded Sampling:** Each search retrieves up to 25 top-ranked records per endpoint to respect keyless daily API limits and keep responses fast. Visual summaries reflect the retrieved sample rather than the entire OpenAlex corpus.
- **Sparse Source Metadata:** Some funding agencies do not report monetary amounts, currencies, or principal investigator names to OpenAlex. Missing fields are displayed as `Not available` rather than estimated or inferred.
- **Currency Separation:** Award totals and averages are grouped strictly by reported currency (`USD`, `EUR`, etc.) and never summed across incompatible currencies.
- **Topic Match Indicator:** FundScope's 0–100% Topic Match Indicator is an explainable local heuristic for ranking within a retrieved sample—it is not an official OpenAlex metric or a funding probability score.

## 8. Installation & Running the Application

### Prerequisites
- Python 3.10+ (tested on Python 3.13)

### Setup & Launch

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open the local URL printed by Streamlit (typically `http://localhost:8501`) in your browser.

> Note: This repository runs locally via Streamlit; no hosted public deployment URL is claimed unless explicitly deployed.

## 9. Testing Instructions & Edge Cases Tested

Run the automated offline test suite (uses mocked HTTP responses in `tests/` and fixtures in `data/test_cases.json`; requires no internet connection):

```bash
python -m pytest -v
```

### Edge Cases Covered
1. **Empty & whitespace-only inputs** (`""`, `"   \t\n  "`) -> friendly validation guidance before making network calls.
2. **Nonsense / gibberish inputs** (`"zxcvbnmqwerty"`, `"12345678"`) -> caught gracefully with plain-language examples.
3. **Invalid year ranges** (`start_year > end_year` or out-of-bounds years) -> clear validation error.
4. **Zero matching API records** -> informative empty state with search broadening tips; brief export disabled to prevent misleading reports.
5. **Slow API responses** (`>= 4000 ms`) -> session caching + subtle latency indicator in sidebar and banner.
6. **Request timeouts & offline connection errors** -> mapped to actionable `OpenAlexAPIError` guidance without tracebacks.
7. **HTTP 4xx, HTTP 429 rate limit, and HTTP 5xx server errors** -> bounded retries on 429/5xx, zero retries on 4xx, friendly user messages.
8. **Invalid JSON or unexpected API payload structure** -> validated cleanly before parsing.
9. **Missing, null, or malformed record fields** (including bad `abstract_inverted_index` entries) -> normalized to `Not available` without crashing.
10. **CSV formula injection & empty brief guard** -> formula-prefix sanitization in CSV exports and `None` brief return when no records exist.

## 10. Screenshots

*Replace these placeholders with local captures after running `streamlit run app.py`:*

- **[Placeholder: Overview & Live Search Dashboard]** — Midnight-navy sidebar, warm off-white editorial workspace, topic pills, KPI cards, and top publication/award previews.
- **[Placeholder: Funding Intelligence View]** — Recorded award notice, currency-grouped amount summary, funder frequency table, and filterable award cards.
- **[Placeholder: Research Trends & Comparison Brief]** — Plotly year/topic/funder charts, side-by-side comparison table, and downloadable Markdown/TXT intelligence brief.

## 11. Two-Minute Demo Flow

See [DEMO.md](DEMO.md) for the exact step-by-step 2-minute walkthrough script covering live search, filtering, visualization, brief export, and edge-case error handling.

## 12. What I Would Build Next

- **Optional User API Key Input (Settings Drawer):** Allow power users to paste their free OpenAlex API key in session state to raise daily keyless limits.
- **Award-to-Outputs Drilldown:** Click a recorded award card's `funded_outputs` / `works_api_url` to inspect the specific papers produced under that grant.
- **Multi-Funder ROR Enrichment:** Automatically fetch `/funders/{id}` metadata for top funders appearing in `/awards` results to show country and homepage links alongside award counts.
- **Saved Workspace Snapshots:** Export and reload comparison shortlists as JSON project files for collaborative research teams.
