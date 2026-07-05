---
name: Valuation & Credit Appraisal Assistant
description: Guides agents in running, maintaining, and testing the ValuationAI appraisal and credit surveillance system (including SQLite cache stores, Streamlit dashboard, Playwright PDF engine, and Pytest configs).
---

# ValuationAI Developer & Agent Guide

This workspace contains an autonomous corporate appraisal and credit surveillance engine anchored to the Indian equities universe. It uses a graph-based workflow of LLM supervisor/worker nodes, an isolated SQLite cache and ticker store, a Streamlit dashboard cockpit, and a Playwright-based PDF report compiler.

---

## 1. Core Architecture & Routing Rules

The workflow has four distinct classification routes in `agent_workflow.py`:
- `bfsi` (Banking, Financial Services, Insurance): Uses the FCFE (Free Cash Flow to Equity) model, risk-adjusted Cost of Equity (K<sub>e</sub>) discounting hurdle, and capital adequacy metrics (CAR, RBI NPA guidelines).
- `tech_services`: Uses the FCFF (Free Cash Flow to Firm) model with a 10-year forecast horizon.
- `pharma_life`: Uses the FCFF model with a 10-year forecast horizon.
- `manufacturing` (Default Route): Uses the FCFF model with a 10-year forecast horizon.

---

## 2. Databases Schema & Caching Policy

The engine maintains two separate SQLite databases:
1. `valuation_cache.db`:
   - Caches completed valuation outputs, balance sheet data, and LLM underwriting theses to avoid duplicate API charges and scraping lags.
2. `ticker_store_v2.db`:
   - Contains index metadata: `ticker`, `company_name`, `index_type` (Large/Mid/Small Cap), `industry`, and `sub_industry`.
   - Automatically refreshed every 90 days (Quarterly TTL) by downloading Nifty 100, Midcap 150, and Smallcap 250 lists directly from NSE archives.

---

## 3. Testing & Verification

Automated tests are located in `test_workflow.py`. To verify changes:
- Run tests in the virtual environment using:
  ```bash
  .venv/Scripts/pytest test_workflow.py -v --symbol=<TICKER>
  ```
- The test harness uses `conftest.py` to intercept the `--symbol` option, dynamically determine its sector profile from `ticker_store_v2.db`, and map it to the correct route with a 10-year horizon.

---

## 4. PDF Compilation & Typography Settings

- **Landscape Layout**: All PDF pages are rendered in A4 Landscape. The global CSS defines `@page { size: A4 landscape; margin: 0; }`.
- **Markdown vs HTML**: Never write raw markdown asterisks (`**`) inside static HTML text in `report_generator.py` templates. Always use `<strong>` tags.
- **Math Characters**: Avoid LaTeX notation blocks (like `$K_d$` or `$ERP$`) or raw escapes (like `\alpha`/`\beta`). Instead use Unicode symbols (`α`, `β`) and standard HTML subscripts (`K<sub>d</sub>`).
