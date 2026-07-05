# ValuationAI: Multi-Agent Corporate Appraisal & Credit Underwriting Cockpit

> [!NOTE]
> This project was developed using **AntiGravity** and **Gemini** for submission to the [5-Day AI Agents Intensive Vibe Coding Course with Google](https://www.kaggle.com/competitions/5-day-ai-agents-intensive-vibecoding-course-with-google) capstone competition on Kaggle.

ValuationAI is an institutional-grade corporate appraisal and credit surveillance system tailored for the Indian equities universe (NSE/BSE). By leveraging the **Google Agent Development Kit (ADK)**, it automates corporate credit audits, DuPont return-on-equity decompositions, Monte Carlo Value-at-Risk (VaR) equity simulations, and compiles professional landscape PDF dossiers via a Playwright-based HTML compiler.

---

## 🏆 Kaggle Capstone Submission Checklist

To satisfy the capstone submission requirements, this project implements **5 out of 6** key course criteria:

- [x] **Antigravity:** Developed entirely in partnership with the Antigravity agentic IDE, using AI-driven pair programming, live terminal loops, and automated verification.
- [x] **Agent / Multi-Agent System (ADK):** Configured as a graph-based multi-agent workflow in `agent_workflow.py` using `google-adk`. Node operations are managed via a central **Supervisor** agent that profiles corporate data and dynamically routes to sector-specific Harvesters, Narratives, Macro, and Calculator nodes.
- [x] **Agent Skills:** Features custom developer-facing instruction sets in the `.agents/` workspace root (see [valuation_credit_agent](file:///.agents/skills/valuation_credit_agent/SKILL.md)) to guide assistant agents through testing, scaling, and maintaining the app.
- [x] **Security Features:**
  - *Key Isolation:* Safely prioritizes `GEMINI_API_KEY` over duplicate API credentials to block client warnings and connection leaks.
  - *Input Sanitization:* Blocks path-traversal and cookie manipulations by sanitizing ticker symbols and Screener session cookie inputs in `app.py`.
  - *XSS Defenses:* Escapes harvested financials and LLM narrative texts prior to executing HTML rendering contexts in Playwright.
- [x] **Deployability:**
  - *Automated Provisioning:* Offers one-click setups (`setup.bat`/`setup.ps1`) to compile virtual environments, dependencies, and headless Chromium drivers.
  - *Zero-Lag Caching:* Implements dual SQLite databases (`valuation_cache.db` and `ticker_store_v2.db`) for offline-resilient runs.
  - *Cloud Ready:* Standardized Streamlit dashboard (`app.py`) optimized for single-shortcut launch and cloud container hosting.
- [ ] **MCP Server** *(Not applicable to this repository)*

---

## 🔄 How It Works: The Multi-Agent Pipeline

The valuation engine is organized as a state-transition graph. Here is how data flows through the system:

```mermaid
graph TD
    A[User Trigger: Streamlit Dashboard / Pytest run] --> B[Supervisor Node: Profiler & Cache Gate]
    
    %% Cache Branch
    B -->|Cache Hit: Load stored appraisal| C[Calculator Node]
    
    %% Scraper Branches
    B -->|bfsi route| D[BFSI Harvester Node]
    B -->|tech_services route| E[Tech Services Harvester Node]
    B -->|pharma_life route| F[Pharma & Life Sciences Harvester Node]
    B -->|manufacturing route| G[Manufacturing Harvester Node]
    
    %% Core pipeline
    D & E & F & G --> H[Narrative Node: Credit Risk SWOT & Thesis]
    H --> I[Macro Node: Sovereign Yield & Target Price Search]
    I --> C
    
    %% Audit & Output
    C --> J[Maker-Checker Audit Validation]
    J --> K[SQLite Database Cache: valuation_cache.db]
    K --> L[PDF compiler: Playwright & Jinja2 template]
    L --> M[A4 Landscape Dossier PDF & Streamlit Dashboard]
```

### Step-by-Step Workflow

1. **Trigger:** The run is initiated via the Streamlit Cockpit (`app.py`) or automated test suites (`test_workflow.py`).
2. **Sector Routing & Cache Gating (`supervisor_node`):**
   - First checks `valuation_cache.db`. On a cache hit (TTL: 12 Hours), it bypasses all scraper and LLM nodes, routing directly to the calculator.
   - On a cache miss, it harvests the live 10-Year G-Sec yield, baseline Equity Risk Premium (ERP), and Brent Crude shifts.
   - Programmatically categorizes the ticker into its sector (`bfsi`, `tech_services`, `pharma_life`, or default `manufacturing`) using data from `ticker_store_v2.db`, Screener, and live web search.
3. **Data Harvesting (`harvester_node`):** Scrapes 3-year P&L, Balance Sheets, Cash Flows, and comparable peer multiples from `screener.in`.
4. **Underwriter Narrative (`narrative_node`):** Generates structured SWOT analysis, credit theses, and risk ratings using Gemini models. If API keys are missing or invalid, it falls back to a smart mock reasoning overlay.
5. **Macro & Consensus Sentinel (`macro_node`):** Checks for Brent crude price shocks (>= 10%), gets analyst consensus targets from `yfinance` (falling back to a Moneycontrol web search if unavailable), and applies high-beta risk overlays (+50 bps discount rate penalty for holdco structures like Adani/ABB or oil shocks).
6. **Quantitative Calculus (`calculator_node`):**
   - Runs a **5-year forecast for Tech Services** (scaling down working capital by 30% and tracking SG&A and human capital operating run-rates).
   - Runs a **10-year forecast for BFSI** (FCFE model, replacing WACC with Cost of Equity, adjusting for statutory reserves, and capping perpetuity growth at 4.00%).
   - Runs a **10-year forecast for Pharma** (capitalizing annual R&D back to EBIT and adding unamortized R&D assets to Equity Value).
   - Runs a **10-year forecast for Manufacturing** (FCFF model with Capex and Depreciation projections).
   - Adjusts for **Corporate Holdcos** (`ADANIENT`/`ABB`): includes 100% of subsidiary investments, capitalizes other non-operating income, and adds a 15% project-cycle cash buffer premium.
   - Computes DuPont ROE matrices, Altman's Z-Score, and runs a Monte Carlo VaR simulator (1,000 trials).
7. **Maker-Checker Audit Loop:** Runs consistency checks (e.g., verifying that the Balance Sheet matches Assets = Liabilities and that perpetuity growth $g$ is less than the discount rate).
8. **Dossier Compiler (`report_generator.py`):** Compiles the state data and charts into an A4 Landscape HTML/Jinja2 template and prints it to a print-ready PDF using headless Playwright.

---

## 🚀 Core Features

- **Dynamic Sector Pipelines:** Custom valuation models (FCFF/FCFE) tailored programmatically to each sector's financial structure.
- **Resilient Web Harvesters:** Real-time web scraping with fallback parsing models to protect against page structure shifts.
- **Monte Carlo Value-at-Risk Simulator:** Modeled over daily historical stock returns to simulate worst-case equity losses at 95% and 99% confidence thresholds.
- **Maker-Checker Safety Checks:** Automatic checks to catch invalid inputs, unbalanced statements, or Gordon Growth formula divergence.
- **Dual SQLite Database Caching:**
  - `valuation_cache.db`: Caches completed appraisal outputs and LLM narratives to prevent redundant API charges and network query lag.
  - `ticker_store_v2.db`: Resolves cascading indexes (Nifty 100, Midcap 150, Smallcap 250) and updates constituents automatically every 90 days.
- **Headless PDF Generation:** Compiles professional credit reports in A4 landscape layout so wide spreadsheets fit perfectly.

---

## 🛠️ Quick Start

### 1. Prerequisites

- Windows OS (recommended for running shortcut files)
- Python 3.9+ installed and added to your system `PATH`
- Active internet connection

### 2. Configure Gemini API Key

ValuationAI uses Gemini models for generating qualitative underwriting comments.

1. Get an API key from Google AI Studio: **[https://aistudio.google.com/api-keys](https://aistudio.google.com/api-keys)**.
2. Create/edit the `.env` file in the project root and add your key:

```env
GEMINI_API_KEY=your_actual_gemini_api_key_here
```

### 3. One-Click Setup

Simply double-click **`setup.bat`** (or execute `./setup.ps1` in PowerShell). This will automatically:

1. Create a Python virtual environment (`.venv`).
2. Upgrade `pip` and install all libraries from `requirements.txt`.
3. Fetch Playwright Chromium headless drivers.
4. Prepare your `.env` configuration file.

*Alternatively, run the manual commands listed in the manual setup section below.*

---

## 🖥️ Running the Application

To launch the Streamlit cockpit dashboard, double-click **`run_app.bat`** or run:

```bash
.venv\Scripts\activate
streamlit run app.py
```

Open your browser to the local address (typically `http://localhost:8501`).

- Filter by index, sector, or select **"Custom Ticker..."** to query any valid NSE/BSE symbol.
- Adjust parameters and trigger **"Run Valuation & Credit Audit"**.

---

## 🧪 Automated Integration Tests

To verify sector routing, cache efficiency, and calculation math, run `pytest`:

```bash
# Run the test suite
.venv\Scripts\pytest test_workflow.py -v --log-cli-level=INFO

# Test a specific custom symbol (e.g. INFY)
.venv\Scripts\pytest test_workflow.py -v --symbol=INFY --log-cli-level=INFO
```

---

## 📁 Repository Map

```
├── .agents/                    # Custom agent instructions and skills
├── agent_workflow.py           # Multi-agent routing graph, scrapers, and calculations
├── app.py                      # Streamlit cockpit UI and layout configurations
├── report_generator.py         # Jinja2 templates and Playwright PDF compilation
├── conftest.py                 # Pytest symbol mappings and sector overrides
├── test_workflow.py            # Automated pytest verification tests
├── requirements.txt            # Python dependencies package list
├── setup.bat                   # Batch entry point for environment setup
├── setup.ps1                   # Environment setup script (virtualenv, dependencies, playwright)
├── run_app.bat                 # Shortcut to launch the Streamlit app
├── ticker_store_v2.db          # constituents metadata cache (refreshes quarterly)
├── valuation_cache.db          # Completed appraisals cache (PRAGMA WAL enabled)
├── pytest.ini                  # Pytest warning filters
└── .env                        # Local configurations (GEMINI_API_KEY)
```

---

## ⚙️ Manual Setup Alternative

If you prefer not to use the automated setup scripts, run these steps in PowerShell:

```powershell
# Create virtual environment
python -m venv .venv

# Activate
.venv\Scripts\activate.ps1

# Install requirements
python -m pip install --upgrade pip
pip install -r requirements.txt

# Install Playwright browser dependencies
.venv\Scripts\playwright install chromium
```
