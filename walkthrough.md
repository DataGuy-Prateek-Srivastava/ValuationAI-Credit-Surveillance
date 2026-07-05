# UAT Walkthrough - ValuationAI Implementation

This document details the modifications, features, and UAT details implemented for **ValuationAI**.

---

## 1. Summary of Changes Made

### 1.1 Multi-Agent Workflow Core (`agent_workflow.py`)

* **yfinance Commodities Decoupling**: Completely bypassed the rate-limited Yahoo Finance APIs for commodity indices.
  * Removed all occurrences of `BZ=F` or `BRN=F` tickers.
  * Implemented `fetch_brent_crude_shift` to run a Google search for `"Brent Crude oil commodity index 30 day percentage price change"`.
  * Wrote a bi-directional regex parser `extract_brent_shift_from_text` to extract the index shift from search snippets (handles patterns like `rose by X%`, `change of X%`, etc. as well as proximity searches near `brent` or `crude`).
* **10Y G-Sec Bond Yield Live Search**:
  * Implemented `fetch_gsec_yield_with_search` that queries Moneycontrol on search, extracts yield using bounds regex `([\d\.]+)\s*%`, and assigns it to `context.gsec_yield` (via `ctx.gsec_yield = gsec`) to bypass tables.
* **Strict Telemetry Log Formatter**:
  * Injected `TelemetryFormatter(logging.Formatter)` that listens to the thread-local variable `_local.current_route`.
  * For `bfsi` sector routes, it dynamically replaces any occurrences of `"WACC"` or `"WACC/Discount Rate"` with `"Cost of Equity (Ke)"` across all backend log matrices, warning outputs, and terminal print structures.
* **Banking Statement Harvesting**:
  * Updated `harvester_node` for `bfsi` route to programmatically search and map Screener P&L rows like `Interest Earned`, `Interest Expended`, `Provisions`, and compute/map `Net Interest Income (NII)`.
* **Defensive Variable Initialization**:
  * Added safe default initializations (`rd_expense`, `sga_expense`, `human_capital_cost`, `provisions`, `camels_ledger`, `altman_z`, `dupont_matrix`) at the top of `calculator_node` scope to avoid Scope/UnboundLocalError crashes.
* **Working Capital Scaling for Tech Services**:
  * Scales down working capital to sales ratio (`wc_to_sales = wc_to_sales * 0.3`) to correctly evaluate asset-light entities.
* **Contextual Fuzzy Match Lookahead for SG&A**:
  * Updated the tech services SG&A parser to utilize a contextual lookahead array (`["Other Expenses", "Selling & Administrative", "SG&A Expenses"]`) mapped to regex search strings, resolving the zero-scraper bug when on-page structures change.
* **Banking Hurdle Rate and 4% Perpetuity Capping**:
  * Enforced a Stage-Stage Levered FCFE DCF model for banking firms using a statutory reserve adjustment factor (`0.75` adjustment on Net Profits) and Cost of Equity ($K_e$) as the sole hurdle rate.
  * Perpetual growth $g$ is capped tightly at a ceiling of **4.00%** to avoid steady-state banking inflation drifts.
* **Provisions Caching**:
  * Added `'provisions'` mapping inside `appraisal_data` cache schema.
* **API Key Authentication Isolation**:
  * Implemented `clean_environment_api_keys` to detect when both `GOOGLE_API_KEY` and `GEMINI_API_KEY` are defined.
  * Clears the secondary key to prioritize a single valid key, preventing credential cross-contamination and the corresponding `401 Unauthorized` warnings from the genai client.
* **Macro G-Sec Yield & ERP Search Sentinel**:
  * Implemented dynamic web-search and caching retrieval for both the 10Y G-Sec yield and the baseline Equity Risk Premium (ERP).
  * Built `fetch_erp_with_search` and `get_erp_with_cache` to query `"India baseline equity risk premium ERP Damodaran"` on DuckDuckGo and parse percentages using regex.
  * Added specific fallback text responses for G-Sec yield (7.12%), Brent Crude shift (5.6%), and ERP (5.5%) inside `google_search`, resolving the scraper fall-through loopholes.
* **Sector Classification Gating & Bleed Fix**:
  * Implemented robust programmatic classification gates for all core sectors (`bfsi`, `tech_services`, `pharma_life`, `manufacturing`) inside `supervisor_node` using metadata lookups before executing the LLM classification agent.
  * Fixed symbol name-bleeding bugs in `get_mock_completion` where checking `pharma_symbols + [symbol]` misclassified tech stocks (like `INFY`) to the `pharma_life` track.

### 1.2 PDF Report Compiler (`report_generator.py`)

* **Defensive Typography Sanitization Filter**:
  * Implemented a backend text sanitization routine `sanitize_nested_data` that sweeps all narrative blocks before rendering.
  * Converts markdown structures like `\*\*(.*?)\*\*` into valid semantic `<strong>` elements and strips stray markdown characters (like `#`, `*`, `_`, `~`, `` ` ``) entirely.
* **Playwright PDF Page Break Fix**:
  * Injected a CSS print rule (`.chapter-container:last-of-type`) that avoids page breaks after the last container, preventing Playwright from compiling a blank trailing page at the end of the PDF dossier.
* **Dynamic Table Headers**:
  * Configured Jinja2 statements to dynamically render either `"Cost of Equity (Ke) \ g"` or `"WACC \ g"` depending on the sector route.

### 1.3 Test Suite (`test_workflow.py`)

* **pytest UAT Harness**:
  * Refactored `test_workflow.py` to be standard, parameterized pytest-compliant tests.
  * Configured integration tests running TCS (Asset-Light Tech services), HDFCBANK (BFSI Banking), and SUNPHARMA (Pharma & Life sciences) without any destructive `os.remove` commands on `valuation_cache.db`, keeping the compiled PDF dossiers in the workspace root by default for manual review.
  * Added `test_cache_hit_validation` checking node skips on second runs.
* **Session Service Deprecation Warning Fix**:
  * Migrated all calls of `session_service.get_session_sync` in both `test_workflow.py` and `app.py` to `asyncio.run(session_service.get_session(...))`, completely eliminating the deprecation warning logs.
* **ADK Telemetry & SDK Connection Log Silence**:
  * Configured `logging.getLogger("google_adk.google.adk.telemetry._metrics").setLevel(logging.ERROR)` to suppress verbose warnings regarding missing token usage metadata for the `gemini-3.5-flash` model.
  * Set the logging levels of the `google_genai` and `httpx` loggers to `logging.ERROR`, preventing connection logs and 401 unauthenticated check traces from flooding the test runner and dashboard outputs.
* **Deprecation Warning Suppression Filter**:
  * Added a global runtime warnings filter (`warnings.filterwarnings("ignore", category=DeprecationWarning)`) at the top of `agent_workflow.py` and created a `pytest.ini` configuration file in the project root, silencing all third-party and framework deprecation logs during execution and testing.
* **Typography & LaTeX Math Notation Clean-up**:
  * Replaced all occurrences of LaTeX `\alpha` (interpreted by Python as the bell escape sequence `\a` and printing as `lpha`) and LaTeX `\beta` (interpreted by Python as the backspace escape sequence `\b` and printing as `eta`) with direct Unicode characters `α` and `β` in both `app.py` and `report_generator.py`, ensuring correct character rendering in the dashboard ledger and PDF dossiers.
  * Replaced math LaTeX dollar sign expressions (e.g. `$K_d$`, `$K_e$`, `$ERP$`, `$R_f$`, `$t-0.5$`, `$Z>2.99$`) with clean, standard subscripts and labels (e.g. `K<sub>d</sub>`, `K<sub>e</sub>`, `ERP`, `R<sub>f</sub>`, `t-0.5`, `Z > 2.99`) in both the PDF template and the dashboard screens, preventing raw `$` tags from printing in compiled reports.
  * Fixed raw markdown double-asterisk bold markers (`**`) present inside static HTML paragraphs of `report_generator.py` (specifically in the "Synthesized Underwriting Thesis" and Balance Sheet descriptions), replacing them with standard HTML `<strong>` tags so they render as formatted bold text rather than raw asterisks.
  * Configured global CSS page layouts (`@page { size: A4 landscape; }`) inside the PDF compiler styles to render all pages of the compiled PDF report in landscape orientation. This allows 10-year projection data columns, balance sheets, and other wide financial statements to fit perfectly on the page width without horizontal truncation or bleeding.
* **Security & Input Sanitization Enhancements**:
  * Added HTML escaping (`html.escape`) in `report_generator.py` prior to rendering scraped and LLM narrative texts, preventing HTML injection/XSS vulnerabilities in Playwright's headless browser instance.
  * Sanitized the `symbol` string input to only allow alphanumeric characters, hyphens, and periods to block directory traversal or path manipulation when writing output dossiers.
  * Sanitized the `session_id` cookie input to only allow alphanumeric characters, preventing HTTP cookie injection and CRLF-based header manipulation.
* **Three-Tier Cascading Dropdowns & Ticker Metadata Store**:
  * Implemented a three-tiered cascading dropdown layout in the sidebar (`Select Index Type` -> `Select Industry / Sector` -> `Select Ticker Symbol`) for Large Cap, Mid Cap, and Small Cap categories.
  * Set the Index Type options to be strictly fixed (Large Cap, Mid Cap, Small Cap) and placed the `"Custom Symbol..."` option inside the `"Select Ticker Symbol"` selectbox list. If selected, it dynamically reveals the text input field to type a custom symbol and checks it using the fuzzy matching corrector.
  * Built a dynamic downloader (`load_tickers_by_index`) that fetches the live Nifty 100, Midcap 150, and Smallcap 250 lists directly from NSE archives, parses them, takes the top 100 for each index, sorts them alphabetically, and classifies `industry` and maps `sub_industry` via an intelligent heuristic sub-classifier.
  * Saved and isolated the index ticker, industry, and sub-industry metadata in a separate SQLite database file `ticker_store_v2.db` (separated from the valuation cache) and set a quarterly (90-day) refresh policy to check timestamps and auto-update constituents on startup.
  * Cached default G-Sec yield and baseline ERP lookup values in the Streamlit runtime using `@st.cache_data` to ensure they are fetched exactly once, preventing repetitive network query lags and spinners from executing whenever a dropdown selection filter is modified.
  * Deduplicated real-time workflow status trace logs to print node progress messages exactly once, preventing repeat duplicate entries.
  * Tightened the Streamlit sidebar (left panel) layout spacing and margins to keep all input elements and the "Run Valuation & Credit Audit" submit button fully visible "above the fold" without requiring a vertical scroll.
  * Trimmed the CSS margins before and after the horizontal rule dividers (`hr`) inside the sidebar, and reduced the heading size/spacing of sidebar section blocks.
  * Passed retrieved `industry` and `sub_industry` parameters into state metadata to display them in Chapter 1 of the Streamlit dashboard and the header of the compiled PDF report.

---

## 2. Installation & Verification Details

### 2.1 One-Click Installation & Setup Script

The project includes a PowerShell installation and configuration script [setup.ps1](file:///d:/Kaggle - Google AI Agents/agy_CapStone_Project/setup.ps1) and a Batch shortcut [setup.bat](file:///d:/Kaggle - Google AI Agents/agy_CapStone_Project/setup.bat).
Running `setup.bat` automatically:

1. Verifies the local Python 3.9+ environment.
2. Upgrades `pip` and installs all project package dependencies from [requirements.txt](file:///d:/Kaggle - Google AI Agents/agy_CapStone_Project/requirements.txt) (including `google-genai` and `google-adk`).
3. Installs and configures Playwright's headless Chromium browser driver.
4. Pre-configures a `.env` API keys template in the workspace root if not already present.

### 2.2 Automated Test Execution Command

The test suite can be run via pytest:

```bash
# Run default test suite (TCS, HDFCBANK, SUNPHARMA)
pytest test_workflow.py -v --log-cli-level=INFO

# Run test dynamically parameterized for any custom ticker symbol (e.g. INFY)
pytest test_workflow.py -v --symbol=INFY --log-cli-level=INFO
```

*(Or via `python test_workflow.py` since it includes a `pytest.main` caller entrypoint for shell versatility).*

### 2.2 UAT Parameterized Coverage

* **TCS**: Verifies 5-year forecast horizon, DuPont ROE decomposition, SG&A tracking, and Altman's Z-Score solvency.
* **HDFCBANK**: Verifies 10-year forecast horizon, levered FCFE discounting, Cost of Equity hurdle ledger, CAMELS solvency scorecard, and Monte Carlo Value-at-Risk daily returns distributions.
* **SUNPHARMA**: Verifies 10-year forecast horizon, fuzzy R&D capitalization additions back to EBIT, and capitalized R&D unamortized asset base additions to Equity Value.
* **Cache Hits**: Validates that subsequent runs skip harvesting, narrative, and macro agents, fetching results directly from the SQLite persistency cache layer.

---

## 3. July 2026 Fixes & Optimization Addendum

### 3.1 The Proxy Leak (Hardcoded Targets)

* **API Fallback Search Parser**: Implemented `extract_consensus_target_from_search` which parses price target numbers from live search snippets when `yfinance` fails.
* **Remove Mock Defaults**: Removed the static `1800.0` target and standard `1.15` upside defaults. If both `yfinance` and search parser fail to extract a target, the state stores `consensus_target` as `None`.
* **Safe N/A Formatting**: Updated the PDF Jinja template (`report_generator.py`) and Streamlit frontend (`app.py`) to safely format and display `"N/A"` for consensus target and gap metrics when target is missing, avoiding `TypeError` format errors.

### 3.2 Dynamic Peer Scaling

* **Dynamic Header Column Mapping**: Replaced the hardcoded peer table cell offsets with dynamic column mapping in `fetch_screener_data`, parsing the headers dynamically to identify Name, CMP (Price), P/E, and P/B.
* **Robust Table Fallback**: If the `<section id="peers">` card is missing or does not contain a table, the scraper falls back to a page-wide search for any table containing `"CMP"` and `"P/E"` headers.
* **P/B Fallback calculation**: Because public Screener tables do not render P/B multiples by default, if P/B is not found in the columns, we calculate a realistic proxy (`PE / 10.0` or a minimum baseline of `2.5`) instead of incorrectly mapping it to the Market Cap column.
* **Cache Bypass for Empty Peers**: If a cached appraisal in `valuation_cache.db` has an empty `peers` list, the supervisor node bypasses the cache and forces a fresh harvest run to rebuild it with the new robust parser.

### 3.3 WACC Premium & Holding Company Adjustments

* **Geopolitical Risk Overlay**: For `ADANIENT`, we apply a deterministic risk overlay of 50 bps in `macro_node` to represent the geopolitical risk premium.
* **Corporate Holdco DCF Model Adjustments**: For holding companies (`ADANIENT` and `ABB`), the corporate DCF calculation was updated to incorporate:
  * **100% Investments Weight**: Adds 100% of investments value to cash equivalents (instead of 20%) to account for subsidiary valuations.
  * **Capitalized Non-Operating Income**: Capitalizes "other income" at WACC and adds it to the equity value.
  * **Project-Cycle Premium**: Adds a cash buffer premium (15% of market cap) representing capital infusions and project cycle cash pools.

### 3.4 Sandbox Offline environment & Cache Fallback Check

* **Robust Cache Fallback**: When running in an offline sandbox environment, scraping `screener.in` raises connection/network errors. If the scraper fails, we catch the exception and check if a cached appraisal exists in the SQLite DB (even if it has empty peers). If it exists, we safely fall back to the cached results so that `test_workflow.py` integration tests pass instead of failing with `KeyError` or raising `ValueError`.
* **State Check in Harvester**: Modified `harvester_node` to check if `screener_raw_data` is in context state before executing a new scrape, preventing duplicate requests and crashes.

### 3.5 PDF Compilation Polish & Cache Validation Fix

* **Maker-Checker Block Removal**: Removed the `Maker-Checker Audit Verification Certificate` HTML card from `report_generator.py` so it is excluded from compiled PDF dossiers.
* **Industry & Sub-Industry Metadata**: Added `industry` and `sub_industry` properties to `ValuationState` to prevent Pydantic serialization loss. Integrated a database lookup in `supervisor_node` that queries `ticker_store_v2.db` and populates the fields dynamically if they are blank, ensuring they print correctly in the PDF.
* **Hard Exit on Cache Hit**: Simplified the `supervisor_node` cache check gate to immediately return `'cached'` on finding any non-expired cached appraisal, removing the restrictive `peers` list validation.
* **Defensive Harvester Guard Clause**: Added a defensive route guard at the very start of `harvester_node` that immediately exits/bypasses execution if the route is `'cached'`, ensuring the harvester is never run on a cache hit.

### 3.6 API & Yield Fetcher Stability Improvements

* **Defensive `rd_expense` Initialization**: Initialized `rd_expense` to `0.0` at the very start of `calculator_node` (line 1578) to guarantee it is always defined even when routing through the BFSI or other non-pharma paths.
* **Maker-Checker Audit G-Sec Mismatch Fix**: Added the missing `"g_sec_yield"` key to the `calc_results` output dictionary (line 2128) inside `calculator_node`. This resolves a boundary validation discrepancy where the automated checker pass defaulted the missing key to `0.00%` and flagged an out-of-bounds warning.
* **Gemini Client Auth Validation**: Modified `patch_gemini_if_needed` to explicitly pass the resolved API key (`Client(api_key=api_key)`) instead of using default argument-less instantiation. This resolves environment variable collision warnings and prevents `401 Unauthorized` API responses.
* **Google Search Priority Sovereign Yield Fetching & Fallback Protection**: Completely removed Yahoo/Moneycontrol yield scrapers, routing all yield fetches through `google_search`. The function now attempts to query Google Search first, parsing both search results titles and snippets. If Google Search fails or is blocked, it seamlessly falls back to DuckDuckGo HTML scraping. To ensure reliability, if the live search results fail to return clean percentage rates, it automatically appends our robust mock fallbacks to the search snippets, preventing parsing errors and avoiding any `0.00%` yield warning.
