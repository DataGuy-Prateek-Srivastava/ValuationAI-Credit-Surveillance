import os
import asyncio
import csv
import io
import json
import urllib.request
import time
import sqlite3
from typing import Dict, Any, Optional
import streamlit as st
import pandas as pd
import numpy as np
import tempfile
import logging
import traceback
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# Import workflow and PDF generator
import agent_workflow
import report_generator

# Retrieve logger
logger = logging.getLogger("ValuationAI")

# Import ADK elements
from google.adk.sessions import InMemorySessionService
from google.adk import Runner
from google.adk.apps import App
from google.genai import types

load_dotenv()

# Prevent API key cross-contamination
if os.environ.get("GOOGLE_API_KEY") and os.environ.get("GEMINI_API_KEY"):
    if os.environ.get("GEMINI_API_KEY").strip():
        os.environ.pop("GOOGLE_API_KEY", None)
        if "api_keys_checked" not in st.session_state:
            logger.info("app: Both GOOGLE_API_KEY and GEMINI_API_KEY were set. Cleared GOOGLE_API_KEY to prioritize GEMINI_API_KEY.")
    else:
        os.environ.pop("GEMINI_API_KEY", None)
        if "api_keys_checked" not in st.session_state:
            logger.info("app: Both GOOGLE_API_KEY and GEMINI_API_KEY were set. Cleared GEMINI_API_KEY to prioritize GOOGLE_API_KEY.")

st.session_state["api_keys_checked"] = True

# Streamlit Configuration
st.set_page_size = "wide"
st.set_page_config(
    page_title="ValuationAI - Underwriting & Appraisal Cockpit",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Fonts & CSS Styling for Premium Aesthetics
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    h1, h2, h3, h4, .outfit-font {
        font-family: 'Outfit', sans-serif;
    }
    .main-header {
        background: linear-gradient(135deg, #1e3a8a, #020617);
        padding: 0.8rem 1.5rem;
        border-radius: 10px;
        margin-bottom: 1.2rem;
        border: 1px solid #1e40af;
        box-shadow: 0 2px 10px rgba(30, 64, 175, 0.1);
    }
    .metric-card {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 1.5rem;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.02);
    }
    .risk-safe {
        border-left: 6px solid #16a34a;
        background-color: #f0fdf4;
    }
    .risk-grey {
        border-left: 6px solid #d97706;
        background-color: #fffbeb;
    }
    .risk-distress {
        border-left: 6px solid #dc2626;
        background-color: #fef2f2;
    }
    /* Compact Sidebar Overrides */
    [data-testid="stSidebarUserContent"] {
        padding-top: 1rem !important;
        padding-bottom: 1rem !important;
        padding-left: 0.8rem !important;
        padding-right: 0.8rem !important;
    }
    [data-testid="stSidebar"] hr {
        margin-top: 0.4rem !important;
        margin-bottom: 0.4rem !important;
    }
    [data-testid="stSidebarUserContent"] .stElementContainer {
        margin-bottom: 0.25rem !important;
    }
</style>
""", unsafe_allow_html=True)

# Main Banner Header
st.markdown("""
<div class="main-header">
    <div style="display: flex; align-items: baseline; justify-content: space-between; gap: 1rem; flex-wrap: wrap;">
        <h1 style="color: white; margin: 0; font-size: 1.8rem; font-weight: 800; letter-spacing: -0.03em;">ValuationAI</h1>
        <p style="color: #93c5fd; margin: 0; font-size: 0.95rem; font-weight: 500;">Autonomous Graph-Based Corporate Appraisal & Credit Surveillance</p>
    </div>
</div>
""", unsafe_allow_html=True)

@st.cache_data
def get_cached_gsec_yield():
    return agent_workflow.fetch_gsec_yield()

@st.cache_data
def get_cached_erp_value():
    return agent_workflow.get_erp_with_cache()

# Sidebar Ingestion Cockpit
st.sidebar.markdown("<h3 class='outfit-font' style='margin-top:0px; margin-bottom:0.4rem; font-size:1.15rem;'>Ingestion Controls</h3>", unsafe_allow_html=True)

def estimate_sub_industry(name: str, industry: str) -> str:
    name_lower = name.lower()
    ind_lower = industry.lower()
    
    if "financial services" in ind_lower:
        if "bank" in name_lower:
            return "Banking"
        elif "insurance" in name_lower or "life" in name_lower:
            return "Insurance"
        elif "finance" in name_lower or "capital" in name_lower:
            return "NBFC & Lending"
        return "Financial Services"
    elif "information technology" in ind_lower or "it" in ind_lower:
        return "IT Services & Consulting"
    elif "healthcare" in ind_lower or "pharmaceuticals" in ind_lower:
        if "pharma" in name_lower or "labs" in name_lower or "laboratories" in name_lower:
            return "Pharmaceuticals"
        return "Healthcare Services"
    elif "automobile" in ind_lower:
        if "motors" in name_lower or "maruti" in name_lower or "mahindra" in name_lower:
            return "Auto Manufacturers"
        return "Auto Parts & Equipment"
    elif "oil gas" in ind_lower:
        return "Refining & Marketing"
    elif "construction materials" in ind_lower or "cement" in ind_lower:
        return "Cement & Materials"
    elif "metals" in ind_lower or "mining" in ind_lower:
        if "steel" in name_lower:
            return "Steel & Iron"
        return "Metals & Mining"
    return industry

@st.cache_data
def load_tickers_by_index() -> Dict[str, Dict[str, Dict[str, str]]]:
    db_path = "ticker_store_v2.db"
    
    # Default fallbacks
    fallbacks = {
        "Large Cap": {
            "RELIANCE": {"name": "Reliance Industries Ltd.", "industry": "Oil Gas & Consumable Fuels", "sub_industry": "Refining & Marketing"},
            "TCS": {"name": "Tata Consultancy Services Ltd.", "industry": "Information Technology", "sub_industry": "IT Services & Consulting"},
            "HDFCBANK": {"name": "HDFC Bank Ltd.", "industry": "Financial Services", "sub_industry": "Banking"},
            "BHARTIARTL": {"name": "Bharti Airtel Ltd.", "industry": "Telecommunication", "sub_industry": "Telecommunication"},
            "ICICIBANK": {"name": "ICICI Bank Ltd.", "industry": "Financial Services", "sub_industry": "Banking"},
            "INFY": {"name": "Infosys Ltd.", "industry": "Information Technology", "sub_industry": "IT Services & Consulting"},
            "SBIN": {"name": "State Bank of India", "industry": "Financial Services", "sub_industry": "Banking"},
            "ITC": {"name": "ITC Ltd.", "industry": "Fast Moving Consumer Goods", "sub_industry": "Fast Moving Consumer Goods"},
            "HINDUNILVR": {"name": "Hindustan Unilever Ltd.", "industry": "Fast Moving Consumer Goods", "sub_industry": "Fast Moving Consumer Goods"},
            "LT": {"name": "Larsen & Toubro Ltd.", "industry": "Construction", "sub_industry": "Construction"},
            "TATASTEEL": {"name": "Tata Steel Ltd.", "industry": "Metals & Mining", "sub_industry": "Steel & Iron"},
            "MARUTI": {"name": "Maruti Suzuki India Ltd.", "industry": "Automobile and Auto Components", "sub_industry": "Auto Manufacturers"}
        },
        "Mid Cap": {
            "IRFC": {"name": "Indian Railway Finance Corp Ltd.", "industry": "Financial Services", "sub_industry": "NBFC & Lending"},
            "PFC": {"name": "Power Finance Corporation Ltd.", "industry": "Financial Services", "sub_industry": "NBFC & Lending"},
            "RECLTD": {"name": "REC Ltd.", "industry": "Financial Services", "sub_industry": "NBFC & Lending"},
            "TATAELXSI": {"name": "Tata Elxsi Ltd.", "industry": "Information Technology", "sub_industry": "IT Services & Consulting"},
            "ASHOKLEY": {"name": "Ashok Leyland Ltd.", "industry": "Capital Goods", "sub_industry": "Capital Goods"},
            "POLYCAB": {"name": "Polycab India Ltd.", "industry": "Capital Goods", "sub_industry": "Capital Goods"},
            "COFORGE": {"name": "Coforge Ltd.", "industry": "Information Technology", "sub_industry": "IT Services & Consulting"},
            "AUBANK": {"name": "AU Small Finance Bank Ltd.", "industry": "Financial Services", "sub_industry": "Banking"},
            "PERSISTENT": {"name": "Persistent Systems Ltd.", "industry": "Information Technology", "sub_industry": "IT Services & Consulting"},
            "YESBANK": {"name": "Yes Bank Ltd.", "industry": "Financial Services", "sub_industry": "Banking"}
        },
        "Small Cap": {
            "SUZLON": {"name": "Suzlon Energy Ltd.", "industry": "Capital Goods", "sub_industry": "Capital Goods"},
            "CDSL": {"name": "Central Depository Services Ltd.", "industry": "Financial Services", "sub_industry": "Financial Services"},
            "IREDA": {"name": "Indian Renewable Energy Dev Agency", "industry": "Financial Services", "sub_industry": "NBFC & Lending"},
            "RITES": {"name": "Rites Ltd.", "industry": "Construction", "sub_industry": "Construction"},
            "HUDCO": {"name": "Housing & Urban Development Corp", "industry": "Financial Services", "sub_industry": "NBFC & Lending"},
            "MCX": {"name": "Multi Commodity Exchange of India", "industry": "Financial Services", "sub_industry": "Financial Services"},
            "RVNL": {"name": "Rail Vikas Nigam Ltd.", "industry": "Construction", "sub_industry": "Construction"},
            "IRCON": {"name": "Ircon International Ltd.", "industry": "Construction", "sub_industry": "Construction"},
            "CENTURYPLY": {"name": "Century Plyboards (India) Ltd.", "industry": "Consumer Durables", "sub_industry": "Consumer Durables"},
            "EASEMYTRIP": {"name": "Easy Trip Planners Ltd.", "industry": "Consumer Services", "sub_industry": "Consumer Services"}
        }
    }
    
    # 1. Check if database needs a quarterly refresh (90 days = 90 * 24 * 3600 seconds)
    refresh_needed = True
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("CREATE TABLE IF NOT EXISTS tickers (category TEXT, symbol TEXT, name TEXT, industry TEXT, sub_industry TEXT, updated_at REAL)")
            cursor.execute("SELECT MIN(updated_at) FROM tickers")
            row = cursor.fetchone()
            if row and row[0] is not None:
                min_time = row[0]
                age_days = (time.time() - min_time) / 86400.0
                if age_days < 90.0:  # Within quarterly window
                    refresh_needed = False
            conn.close()
        except Exception as e:
            logger.warning(f"Error checking ticker DB timestamp: {e}")
            
    # 2. Perform refresh if needed
    if refresh_needed:
        logger.info("Ticker database refresh triggered (quarterly check). Downloading from NSE...")
        urls = {
            "Large Cap": "https://archives.nseindia.com/content/indices/ind_nifty100list.csv",
            "Mid Cap": "https://archives.nseindia.com/content/indices/ind_niftymidcap150list.csv",
            "Small Cap": "https://archives.nseindia.com/content/indices/ind_niftysmallcap250list.csv"
        }
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        fresh_data = {}
        
        for index_name, url in urls.items():
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=5) as response:
                    csv_data = response.read().decode('utf-8')
                    lines = csv_data.splitlines()
                    
                    csv_start = 0
                    for i, line in enumerate(lines):
                        if "Company Name,Industry,Symbol" in line or "Company Name, Industry, Symbol" in line:
                            csv_start = i
                            break
                            
                    csv_content = "\n".join(lines[csv_start:])
                    reader = csv.DictReader(io.StringIO(csv_content))
                    
                    rows = []
                    for r in reader:
                        company_key = next((k for k in r.keys() if k and 'company' in k.lower()), None)
                        symbol_key = next((k for k in r.keys() if k and 'symbol' in k.lower()), None)
                        industry_key = next((k for k in r.keys() if k and 'industry' in k.lower()), None)
                        
                        if not company_key or not symbol_key or not r.get(symbol_key):
                            continue
                            
                        name = r[company_key].strip()
                        sym = r[symbol_key].strip()
                        ind = r[industry_key].strip() if industry_key else "General"
                        sub_ind = estimate_sub_industry(name, ind)
                        rows.append((sym, name, ind, sub_ind))
                    
                    # Sort alphabetically by symbol and limit to top 100
                    rows.sort(key=lambda x: x[0])
                    top_100 = rows[:100]
                    fresh_data[index_name] = {sym: {"name": name, "industry": ind, "sub_industry": sub_ind} for sym, name, ind, sub_ind in top_100}
            except Exception as e:
                logger.warning(f"Could not load live {index_name} tickers, using fallbacks: {e}")
                fresh_data[index_name] = fallbacks[index_name]
                
        # Write fresh data to ticker_store.db
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("CREATE TABLE IF NOT EXISTS tickers (category TEXT, symbol TEXT, name TEXT, industry TEXT, sub_industry TEXT, updated_at REAL)")
            cursor.execute("DELETE FROM tickers")  # Clear old
            
            now = time.time()
            for category, d in fresh_data.items():
                for sym, info in d.items():
                    cursor.execute("INSERT INTO tickers (category, symbol, name, industry, sub_industry, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                                   (category, sym, info["name"], info["industry"], info["sub_industry"], now))
            conn.commit()
            conn.close()
            logger.info("Ticker database successfully populated and saved to ticker_store.db")
        except Exception as e:
            logger.error(f"Error saving tickers to database: {e}")
            
    # 3. Load from DB and return
    result = {"Large Cap": {}, "Mid Cap": {}, "Small Cap": {}}
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS tickers (category TEXT, symbol TEXT, name TEXT, industry TEXT, sub_industry TEXT, updated_at REAL)")
        cursor.execute("SELECT category, symbol, name, industry, sub_industry FROM tickers ORDER BY symbol ASC")
        for row in cursor.fetchall():
            cat, sym, name, ind, sub_ind = row
            if cat in result:
                result[cat][sym] = {"name": name, "industry": ind, "sub_industry": sub_ind}
        conn.close()
    except Exception as e:
        logger.error(f"Error reading tickers from DB: {e}")
        
    # If the database reading returned empty lists for any reason, fall back
    for cat in ["Large Cap", "Mid Cap", "Small Cap"]:
        if not result[cat]:
            result[cat] = fallbacks[cat]
            
    return result

TICKERS_BY_INDEX = load_tickers_by_index()

index_choice = st.sidebar.selectbox(
    "Select Index Type",
    options=["Large Cap", "Mid Cap", "Small Cap"],
    index=0
)

category_tickers = TICKERS_BY_INDEX[index_choice]

# Extract unique industries in this index
industries = sorted(list(set(info["industry"] for info in category_tickers.values() if info.get("industry"))))

industry_choice = st.sidebar.selectbox(
    "Select Industry / Sector",
    options=["All Industries"] + industries,
    index=0
)

if industry_choice == "All Industries":
    filtered_tickers = category_tickers
else:
    filtered_tickers = {k: v for k, v in category_tickers.items() if v.get("industry") == industry_choice}
    
# Append "Custom Symbol..." to the ticker choices
ticker_options = list(filtered_tickers.keys()) + ["Custom Symbol..."]

ticker_choice = st.sidebar.selectbox(
    "Select Ticker Symbol",
    options=ticker_options,
    format_func=lambda x: f"{x} - {filtered_tickers[x]['name']}" if x in filtered_tickers else x,
    index=0
)

if ticker_choice == "Custom Symbol...":
    custom_symbol = st.sidebar.text_input("Enter Custom NSE/BSE Symbol", value="").strip().upper()
    custom_symbol = "".join(c for c in custom_symbol if c.isalnum() or c in ".-")
    symbol = custom_symbol
    
    if symbol:
        import difflib
        all_flat = {}
        for cat, d in TICKERS_BY_INDEX.items():
            all_flat.update(d)
        close_matches = difflib.get_close_matches(symbol, list(all_flat.keys()), n=1, cutoff=0.5)
        if close_matches:
            suggested = close_matches[0]
            st.sidebar.info(f"💡 Did you mean **{suggested}** ({all_flat[suggested]['name']})?")
            if st.sidebar.checkbox(f"Use suggested ticker: {suggested}", value=True):
                symbol = suggested
else:
    symbol = ticker_choice

session_id = st.sidebar.text_input("Screener Session ID Cookie (Optional)", type="password", help="Active sessionid cookie from screener.in to bypass IP rate limits").strip()
if session_id:
    session_id = "".join(c for c in session_id if c.isalnum())
else:
    session_id = None

st.sidebar.markdown("---")
st.sidebar.markdown("<h3 class='outfit-font' style='margin-top:0.2rem; margin-bottom:0.4rem; font-size:1.15rem;'>Macro Parameters</h3>", unsafe_allow_html=True)

# Fetch current default yield and ERP once, caching them to avoid network calls on every rerun
with st.spinner("Fetching India 10Y G-Sec Yield..."):
    default_gsec = get_cached_gsec_yield()

with st.spinner("Fetching Baseline Equity Risk Premium..."):
    default_erp = get_cached_erp_value()

gsec_override = st.sidebar.number_input("India 10Y G-Sec Yield Override (%)", value=float(default_gsec * 100.0), min_value=1.0, max_value=20.0, step=0.05) / 100.0
erp_input = st.sidebar.number_input("Baseline Equity Risk Premium (%)", value=float(default_erp * 100.0), min_value=1.0, max_value=15.0, step=0.1) / 100.0

st.sidebar.markdown("---")
st.sidebar.markdown("<p style='font-size:0.75rem; color:#64748b; margin-top:-0.2rem; margin-bottom:0.2rem;'>ValuationAI Engine anchored to Indian equities universe (INR). Uses Screener.in and yfinance.</p>", unsafe_allow_html=True)

# Setup ADK Runner
wf = agent_workflow.root_agent
app_container = App(name="ValuationAI", root_agent=wf)
session_service = InMemorySessionService()
runner = Runner(app=app_container, session_service=session_service, auto_create_session=True)

# Click Execution Handler
if st.sidebar.button("Run Valuation & Credit Audit", use_container_width=True):
    status_placeholder = st.empty()
    with status_placeholder:
        status_box = st.status("Initializing Workflow Engine...", expanded=True)
    
    # Run the Workflow
    try:
        msg = types.Content(parts=[types.Part.from_text(text="run")])
        
        # Fetch industry and sub_industry from ticker_store.db
        industry = "General"
        sub_industry = "General"
        try:
            conn = sqlite3.connect("ticker_store_v2.db")
            cursor = conn.cursor()
            cursor.execute("SELECT industry, sub_industry FROM tickers WHERE symbol = ?", (symbol,))
            row = cursor.fetchone()
            if row:
                industry, sub_industry = row
            conn.close()
        except Exception as e:
            logger.warning(f"Failed to fetch industry details: {e}")

        # Override initial state
        state_data = {
            "symbol": symbol,
            "session_id": session_id,
            "g_sec_yield": gsec_override,
            "erp": erp_input,
            "industry": industry,
            "sub_industry": sub_industry
        }
        
        # Generator for real-time trace
        events = runner.run(
            user_id="underwriter_1",
            session_id=f"audit_{symbol}",
            new_message=msg,
            state_delta=state_data
        )
        
        logs = []
        for ev in events:
            # Check what node completed
            node_path = ev.node_info.path if ev.node_info else ""
            author = ev.author or ""
            
            msg = None
            if "supervisor" in node_path or "supervisor" in author:
                status_box.update(label="Supervisor Node running: Scraping G-Sec and Classifying Sector...", state="running")
                msg = "✔ Supervisor Node: classification and G-Sec Yield locked."
            elif "harvester" in node_path or "harvester" in author:
                status_box.update(label="Harvester Node running: Scraping Screener profit-loss, balance-sheet, and cash-flow...", state="running")
                msg = "✔ Harvester Node: Ingested tables and rating reports."
            elif "narrative" in node_path or "narrative_analyst" in author:
                status_box.update(label="Narrative Node running: AD-CoT Credit rating and SEBI filing analysis...", state="running")
                msg = "✔ Narrative Node: Filings analyzed, qualitative risk WACC penalty calculated."
            elif "macro" in node_path or "macro_sentinel" in author:
                status_box.update(label="Macro Sentinel Node running: Querying consensus targets and Brent crude shifts...", state="running")
                msg = "✔ Macro Sentinel Node: Commodity shock and target price updated."
            elif "calculator" in node_path or "calculator" in author:
                status_box.update(label="Calculator Node running: Isolated quantitative core calculations...", state="running")
                msg = "✔ Calculator Node: Cash flows discounted, Altman Z-Score and VaR calculated."
            
            pass
            
        status_placeholder.empty()
        
        # Retrieve session context state
        session = asyncio.run(session_service.get_session(app_name="ValuationAI", user_id="underwriter_1", session_id=f"audit_{symbol}"))
        state = session.state
        
        # Copy to session state for persistence across Streamlit updates
        st.session_state['state_data'] = state
        st.session_state['results'] = state.get('calculation_results', {})
        st.session_state['success'] = True
        st.session_state['computed_symbol'] = symbol
        
    except Exception as e:
        status_box.update(label="Execution Failed!", state="error")
        logger.error("Error during Streamlit workflow execution for symbol %s: %s", symbol, e, exc_info=True)
        st.error(f"Error during graph execution: {e}")
        st.code(traceback.format_exc())

# Render Results UI
if st.session_state.get('success'):
    sd = st.session_state['state_data']
    res = st.session_state['results']
    is_bfsi = sd.get('sector_type') == 'bfsi'
    
    # If the current selected symbol or inputs are different from the computed state,
    # show a warning and apply a blurred/faded overlay style.
    symbol_changed = st.session_state.get('computed_symbol') != symbol
    gsec_changed = abs(sd.get('g_sec_yield', 0.0) - gsec_override) > 1e-5
    erp_changed = abs(sd.get('erp', 0.0) - erp_input) > 1e-5
    inputs_altered = symbol_changed or gsec_changed or erp_changed
    
    if inputs_altered:
        st.warning(f"⚠️ **Selection/Parameters Changed**: The results displayed below belong to a previous computation. Click **'Run Valuation & Credit Audit'** in the sidebar to run appraisal calculations for the current selection.", icon="⏳")
        st.markdown('<div style="opacity: 0.35; pointer-events: none; filter: blur(1.5px); position: relative; transition: all 0.3s ease;">', unsafe_allow_html=True)
        
    st.markdown("---")
    st.markdown(f"<h2 class='outfit-font' style='margin-bottom:0.5rem;'>Underwriting Assessment: {sd.get('company_name', symbol)}</h2>", unsafe_allow_html=True)
    
    # Red Flag Banner (Only shown in case of <=0 Raw Intrinsic Value)
    raw_val = res.get("raw_intrinsic_value")
    if raw_val is None:
        raw_val = res.get("intrinsic_value", 0.0)
        
    if raw_val <= 0:
        audit = res.get("maker_checker_audit", {})
        cautions = audit.get("cautions", []) if audit else []
        if cautions:
            cautions_str = "\n".join([f"- {c}" for c in cautions])
        else:
            cautions_str = f"- Raw intrinsic share value calculated is non-positive (INR {raw_val:.2f})."
        st.error(f"🚨 **Red Flag: Underwriting boundaries violated.**\n{cautions_str}")
    st.markdown("<div style='margin-bottom:1.5rem;'></div>", unsafe_allow_html=True)
    
    # 4 Main Cards Summary
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <p style="margin:0; font-size:0.8rem; color:#64748b; font-weight:600; text-transform:uppercase;">DCF Intrinsic Value</p>
            <p style="margin:0.2rem 0; font-size:1.8rem; font-weight:800; color:#1e3a8a; font-family:'Outfit';">INR {res.get('intrinsic_value', 0.0):.2f}</p>
            <p style="margin:0; font-size:0.75rem; color:#64748b;">Current Price: INR {sd.get('current_price', 0.0):.2f}</p>
        </div>
        """, unsafe_allow_html=True)
        
    with col2:
        margin_safety = 0.0
        c_price = sd.get('current_price', 1.0)
        i_price = res.get('intrinsic_value', 1.0)
        if i_price > 0:
            margin_safety = (1.0 - c_price / i_price) * 100.0
            
        margin_lbl = "Discount" if margin_safety >= 0 else "Premium"
        margin_color = "#16a34a" if margin_safety >= 0 else "#dc2626"
        
        target_val = res.get('consensus_target')
        if target_val and target_val > 0:
            upside_val = ((target_val - c_price)/c_price)*100.0
            upside_str = f"{upside_val:.1f}%"
        else:
            upside_str = "N/A"
            
        st.markdown(f"""
        <div class="metric-card">
            <p style="margin:0; font-size:0.8rem; color:#64748b; font-weight:600; text-transform:uppercase;">Margin of Safety</p>
            <p style="margin:0.2rem 0; font-size:1.8rem; font-weight:800; color:{margin_color}; font-family:'Outfit';">{abs(margin_safety):.2f}% {margin_lbl}</p>
            <p style="margin:0; font-size:0.75rem; color:#64748b;">Consensus Upside: {upside_str}</p>
        </div>
        """, unsafe_allow_html=True)
        
    with col3:
        z_score = res.get('altman_z_score', 0.0)
        z_zone = res.get('altman_zone', 'Unknown')
        z_class = "risk-safe" if z_zone == "Safe Zone" else ("risk-grey" if z_zone == "Grey Zone" else "risk-distress")
        z_color = "#16a34a" if z_zone == "Safe Zone" else ("#d97706" if z_zone == "Grey Zone" else "#dc2626")
        
        lbl_title = "Capital Adequacy (CAR)" if is_bfsi else "Altman Z-Score Solvency"
        lbl_val = f"{z_score:.2f}%" if is_bfsi else f"{z_score:.2f}"
        lbl_sub = f"CAR Solvency: {z_zone}" if is_bfsi else f"Zone: {z_zone}"
        
        st.markdown(f"""
        <div class="metric-card {z_class}">
            <p style="margin:0; font-size:0.8rem; color:#64748b; font-weight:600; text-transform:uppercase;">{lbl_title}</p>
            <p style="margin:0.2rem 0; font-size:1.8rem; font-weight:800; color:{z_color}; font-family:'Outfit';">{lbl_val}</p>
            <p style="margin:0; font-size:0.75rem; color:#64748b;">{lbl_sub}</p>
        </div>
        """, unsafe_allow_html=True)
        
    with col4:
        rate_lbl = "Hurdle Rate (Ke)" if is_bfsi else "Discount Rate (WACC)"
        st.markdown(f"""
        <div class="metric-card">
            <p style="margin:0; font-size:0.8rem; color:#64748b; font-weight:600; text-transform:uppercase;">{rate_lbl}</p>
            <p style="margin:0.2rem 0; font-size:1.8rem; font-weight:800; color:#1e3a8a; font-family:'Outfit';">{res.get('wacc_adjusted', 0.0):.2f}%</p>
            <p style="margin:0; font-size:0.75rem; color:#64748b;">Risk Penalty Premium: {sd.get('narrative_alpha_bps', 0.0) + sd.get('macro_overlay_shock_bps', 0.0):.0f} bps</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    
    # 8 Chapters Tabbed Panel
    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs([
        "Ch 1: Profile",
        "Ch 2: Ingestion financials",
        "Ch 3: Horizon Cash Flows",
        "Ch 4: Cost of Capital Ledger",
        "Ch 5: Sensitivity & Peers",
        "Ch 6: Valuation Field",
        "Ch 7: Solvency & VaR",
        "Ch 8: Geopolitical Addendum"
    ])
    
    # Chapter 1: Profile
    with tab1:
        if is_bfsi:
            st.markdown("<h3 class='outfit-font'>Chapter 1: One-Page Profile & Sector-Specific Analysis Matrix</h3>", unsafe_allow_html=True)
            st.write(f"**Company Profile:** {sd.get('company_name')} is classified as a **{sd.get('sector')}** financial institution with a **{sd.get('forecast_years')}-year forecast horizon**.")
            st.write(f"**Industry:** {sd.get('industry', 'General')} | **Sub-Industry:** {sd.get('sub_industry', 'General')}")
            st.markdown(f"**<span title=\"The total market value of the company's outstanding shares of stock.\">Market Cap</span>:** INR {sd.get('market_cap'):,.2f} Crores | **Current Price:** INR {sd.get('current_price'):,.2f} | **<span title=\"The net asset value of the company, calculated as total assets minus total liabilities.\">Book Value</span>:** INR {sd.get('book_value'):,.2f}", unsafe_allow_html=True)
            st.markdown("#### Trailing 3-Year Historical Banking Ratios")
            ratios_df = pd.DataFrame(res.get('dupont_matrix', []))
            if not ratios_df.empty:
                ratios_df.columns = ["Financial Year", "Net Interest Margin (%)", "Return on Assets (%)", "Yield-to-Cost Spread (%)"]
                st.dataframe(ratios_df, hide_index=True, use_container_width=True)
        else:
            st.markdown("<h3 class='outfit-font'>Chapter 1: One-Page Profile & 3-Tier DuPont Matrix</h3>", unsafe_allow_html=True)
            st.write(f"**Company Profile:** {sd.get('company_name')} is classified as a **{sd.get('sector')}** business with a **{sd.get('forecast_years')}-year forecast horizon**.")
            st.write(f"**Industry:** {sd.get('industry', 'General')} | **Sub-Industry:** {sd.get('sub_industry', 'General')}")
            st.markdown(f"**<span title=\"The total market value of the company's outstanding shares of stock.\">Market Cap</span>:** INR {sd.get('market_cap'):,.2f} Crores | **Current Price:** INR {sd.get('current_price'):,.2f} | **<span title=\"The net asset value of the company, calculated as total assets minus total liabilities.\">Book Value</span>:** INR {sd.get('book_value'):,.2f}", unsafe_allow_html=True)
            st.markdown("#### 3-Tier DuPont Efficiency Analysis Matrix")
            dupont_df = pd.DataFrame(res.get('dupont_matrix', []))
            if not dupont_df.empty:
                dupont_df.columns = ["Financial Year", "Return on Equity (%)", "Net Profit Margin (%)", "Asset Turnover (x)", "Equity Multiplier (x)"]
                st.dataframe(dupont_df, hide_index=True, use_container_width=True)
            
            if sd.get('sector_type') == 'pharma_life':
                st.info(f"**Pharma Track R&D Capitalization:** Latest annual R&D is INR {res.get('rd_expense', 0.0)/10000000.0:.2f} Cr, creating a capitalized asset base of INR {res.get('rd_asset_base', 0.0)/10000000.0:.2f} Cr.")
            elif sd.get('sector_type') == 'tech_services':
                st.info(f"**Tech Services Operating Run-rates:** Latest SG&A is INR {res.get('sga_expense', 0.0)/10000000.0:.2f} Cr, and Human Capital operating run-rate is INR {res.get('human_capital_cost', 0.0)/10000000.0:.2f} Cr.")
            
    # Chapter 2: Ingestion financials
    with tab2:
        st.markdown("<h3 class='outfit-font'>Chapter 2: Ingested Financial Statements</h3>", unsafe_allow_html=True)
        st.write("Vertical Common-Size statement tables normalised in absolute **INR** terms (Crores).")
        
        # Display BS table
        st.markdown("#### Ingested Balance Sheet (INR Crores)")
        bs_raw = sd.get('financials', {}).get('balance_sheet', {})
        bs_years = bs_raw.get('_years', [])
        if bs_years:
            bs_display = {}
            for k, yr_map in bs_raw.items():
                if k == "_years":
                    continue
                bs_display[k] = [round(yr_map.get(y, 0.0) / 10000000.0, 2) for y in bs_years[-5:]]
            bs_df = pd.DataFrame(bs_display, index=bs_years[-5:]).T
            st.dataframe(bs_df, use_container_width=True)
            
    # Chapter 3: Horizon Cash Flows
    with tab3:
        if is_bfsi:
            st.markdown("<h3 class='outfit-font'>Chapter 3: Free Cash Flow to Equity (FCFE) Projections</h3>", unsafe_allow_html=True)
            st.write("Explicit projections discounted under a half-year convention index structure (t-0.5) using FCFE model.")
            fcfe_list = res.get('explicit_forecast_flows', [])
            if fcfe_list:
                fcfe_df = pd.DataFrame(fcfe_list)
                fcfe_df.columns = ["Year Index", "Projected Net Profit (Cr)", "Regulatory Capital Change (Cr)", "Projected FCFE (Cr)", "Discount Factor (t-0.5)", "PV of FCFE (Cr)"]
                fcfe_df["Projected Net Profit (Cr)"] = fcfe_df["Projected Net Profit (Cr)"] / 10000000.0
                fcfe_df["Regulatory Capital Change (Cr)"] = fcfe_df["Regulatory Capital Change (Cr)"] / 10000000.0
                fcfe_df["Projected FCFE (Cr)"] = fcfe_df["Projected FCFE (Cr)"] / 10000000.0
                fcfe_df["PV of FCFE (Cr)"] = fcfe_df["PV of FCFE (Cr)"] / 10000000.0
                st.dataframe(fcfe_df, hide_index=True, use_container_width=True)
                
                pv_exp = res.get('pv_explicit_flows')
                pv_t_val = res.get('pv_terminal_value')
                eq_val = res.get('equity_value')
                
                pv_exp_str = f"INR {pv_exp/10000000.0:.2f} Cr" if pv_exp is not None else "N/A"
                pv_t_str = f"INR {pv_t_val/10000000.0:.2f} Cr" if pv_t_val is not None else "N/A"
                eq_val_str = f"INR {eq_val/10000000.0:.2f} Cr" if eq_val is not None else "N/A"
                
                st.markdown(f"**<span title=\"The present value of Free Cash Flow to Equity projected over the forecast horizon.\">PV of Explicit FCFE Flows</span>:** {pv_exp_str}", unsafe_allow_html=True)
                st.markdown(f"**<span title=\"The present value of the company's value beyond the explicit forecast horizon, assuming perpetuity growth.\">PV of Terminal Value</span> (capped perpetuity growth at {sd.get('perpetuity_growth_rate')*100:.2f}%):** {pv_t_str}", unsafe_allow_html=True)
                st.markdown(f"**<span title=\"The total value of equity, calculated as the sum of PV of explicit flows and PV of terminal value.\">Resulting Equity Value</span>:** {eq_val_str}", unsafe_allow_html=True)
        else:
            st.markdown("<h3 class='outfit-font'>Chapter 3: Free Cash Flow to Firm (FCFF) Projections</h3>", unsafe_allow_html=True)
            st.write("Explicit projections discounted under a half-year convention index structure (t-0.5) using FCFF model.")
            fcff_list = res.get('explicit_forecast_flows', [])
            if fcff_list:
                fcff_df = pd.DataFrame(fcff_list)
                fcff_df.columns = ["Year Index", "Projected Sales (Cr)", "Projected EBIT (Cr)", "Projected FCFF (Cr)", "Discount Factor (t-0.5)", "PV of FCFF (Cr)"]
                fcff_df["Projected Sales (Cr)"] = fcff_df["Projected Sales (Cr)"] / 10000000.0
                fcff_df["Projected EBIT (Cr)"] = fcff_df["Projected EBIT (Cr)"] / 10000000.0
                fcff_df["Projected FCFF (Cr)"] = fcff_df["Projected FCFF (Cr)"] / 10000000.0
                fcff_df["PV of FCFF (Cr)"] = fcff_df["PV of FCFF (Cr)"] / 10000000.0
                st.dataframe(fcff_df, hide_index=True, use_container_width=True)
                
                pv_exp = res.get('pv_explicit_flows')
                pv_t_val = res.get('pv_terminal_value')
                ent_val = res.get('enterprise_value')
                
                pv_exp_str = f"INR {pv_exp/10000000.0:.2f} Cr" if pv_exp is not None else "N/A"
                pv_t_str = f"INR {pv_t_val/10000000.0:.2f} Cr" if pv_t_val is not None else "N/A"
                ent_val_str = f"INR {ent_val/10000000.0:.2f} Cr" if ent_val is not None else "N/A"
                
                st.markdown(f"**<span title=\"The present value of Free Cash Flow to Firm projected over the forecast horizon.\">PV of Explicit Cash Flows</span>:** {pv_exp_str}", unsafe_allow_html=True)
                st.markdown(f"**<span title=\"The present value of the company's value beyond the explicit forecast horizon, assuming perpetuity growth.\">PV of Terminal Value</span> (capped perpetuity growth at {sd.get('perpetuity_growth_rate')*100:.2f}%):** {pv_t_str}", unsafe_allow_html=True)
                st.markdown(f"**<span title=\"The total value of the firm's core operations, calculated as the sum of PV of explicit flows and PV of terminal value.\">Resulting Enterprise Value (EV)</span>:** {ent_val_str}", unsafe_allow_html=True)

    # Chapter 4: Cost of Capital Ledger
    with tab4:
        # Get values safely
        ke_val = res.get('ke')
        if ke_val is None:
            ke_val = (gsec_override + sd.get('beta', 1.0) * erp_input) * 100.0
            
        kd_val = res.get('kd')
        if kd_val is None:
            kd_val = (gsec_override + 0.015) * 100.0
            
        wacc_unadj_val = res.get('wacc_unadjusted')
        if wacc_unadj_val is None:
            wacc_unadj_val = res.get('wacc_adjusted', ke_val) if res.get('wacc_adjusted') is not None else ke_val
            
        wacc_adj_val = res.get('wacc_adjusted')
        if wacc_adj_val is None:
            wacc_adj_val = wacc_unadj_val

        if is_bfsi:
            st.markdown("<h3 class='outfit-font'>Chapter 4: Cost of Equity Hurdle Rate Ledger</h3>", unsafe_allow_html=True)
            col_c1, col_c2 = st.columns(2)
            with col_c1:
                st.markdown("#### CAPM Cost of Equity (Ke)")
                st.markdown(f'- <span title="The yield on 10-year Indian Government Securities, representing the baseline risk-free return in the market.">Risk-Free Rate (Rf)</span>: **{gsec_override*100:.2f}%**', unsafe_allow_html=True)
                st.markdown(f'- <span title="A measure of the stock\'s volatility relative to the broader market index (Nifty 50). A beta > 1 means higher volatility.">Asset Beta (β)</span>: **{sd.get("beta"):.2f}**', unsafe_allow_html=True)
                st.markdown(f'- <span title="The premium required by investors to hold risky equities over risk-free government bonds.">Equity Risk Premium (ERP)</span>: **{erp_input*100:.2f}%**', unsafe_allow_html=True)
                st.markdown(f'- <span title="The return required by equity shareholders, calculated using the CAPM model: Ke = Rf + Beta * ERP.">Cost of Equity (Ke)</span>: **{ke_val:.2f}%**', unsafe_allow_html=True)
            with col_c2:
                st.markdown("#### Hurdle Rate Construction")
                st.markdown(f'- <span title="The return required by equity shareholders, calculated using the CAPM model: Ke = Rf + Beta * ERP.">Base Cost of Equity (Ke)</span>: **{ke_val:.2f}%**', unsafe_allow_html=True)
                st.markdown(f'- <span title="Qualitative risk penalty added to cost of capital based on narrative analysis of SEBI filings, credit ratings, etc.">Narrative risk adjustment (α)</span>: **{sd.get("narrative_alpha_bps"):.0f} bps**', unsafe_allow_html=True)
                st.markdown(f'- <span title="Macroeconomic risk shock overlay added to cost of capital based on commodities (e.g. Brent crude shift) and macro stress signals.">Macro overlay adjustment</span>: **{sd.get("macro_overlay_shock_bps"):.0f} bps**', unsafe_allow_html=True)
                st.markdown(f'- **<span title="The final risk-adjusted discount rate used to calculate the present value of future cash flows.">Final Hurdle Rate (Discount Rate)</span>: {wacc_adj_val:.2f}%**', unsafe_allow_html=True)
        else:
            st.markdown("<h3 class='outfit-font'>Chapter 4: Cost of Capital (WACC) Construction Ledger</h3>", unsafe_allow_html=True)
            col_c1, col_c2 = st.columns(2)
            with col_c1:
                st.markdown("#### CAPM Cost of Equity (Ke)")
                st.markdown(f'- <span title="The yield on 10-year Indian Government Securities, representing the baseline risk-free return in the market.">Risk-Free Rate (Rf)</span>: **{gsec_override*100:.2f}%**', unsafe_allow_html=True)
                st.markdown(f'- <span title="A measure of the stock\'s volatility relative to the broader market index (Nifty 50). A beta > 1 means higher volatility.">Asset Beta (β)</span>: **{sd.get("beta"):.2f}**', unsafe_allow_html=True)
                st.markdown(f'- <span title="The premium required by investors to hold risky equities over risk-free government bonds.">Equity Risk Premium (ERP)</span>: **{erp_input*100:.2f}%**', unsafe_allow_html=True)
                st.markdown(f'- <span title="The return required by equity shareholders, calculated using the CAPM model: Ke = Rf + Beta * ERP.">Cost of Equity (Ke)</span>: **{ke_val:.2f}%**', unsafe_allow_html=True)
            with col_c2:
                st.markdown("#### WACC Ledger")
                st.markdown(f'- <span title="The pre-tax borrowing cost of the company, generally pegged to G-Sec yield plus a corporate spread.">Cost of Debt (Kd)</span>: **{kd_val:.2f}%**', unsafe_allow_html=True)
                st.markdown(f'- <span title="The weighted average cost of capital before applying risk penalties, weighting equity and debt by capital structure.">Unadjusted WACC</span>: **{wacc_unadj_val:.2f}%**', unsafe_allow_html=True)
                st.markdown(f'- <span title="Qualitative risk penalty added to cost of capital based on narrative analysis of SEBI filings, credit ratings, etc.">Narrative risk adjustment (α)</span>: **{sd.get("narrative_alpha_bps"):.0f} bps**', unsafe_allow_html=True)
                st.markdown(f'- <span title="Macroeconomic risk shock overlay added to cost of capital based on commodities (e.g. Brent crude shift) and macro stress signals.">Macro overlay adjustment</span>: **{sd.get("macro_overlay_shock_bps"):.0f} bps**', unsafe_allow_html=True)
                st.markdown(f'- **<span title="The final risk-adjusted discount rate used to calculate the present value of future cash flows.">Final Adjusted WACC (Discount Rate)</span>: {wacc_adj_val:.2f}%**', unsafe_allow_html=True)

    # Chapter 5: Sensitivity & Peers
    with tab5:
        st.markdown("<h3 class='outfit-font'>Chapter 5: Comparable Company & Two-Dimensional Sensitivity Grid</h3>", unsafe_allow_html=True)
        st.markdown("#### Comparable Company Peer Array")
        peers_df = pd.DataFrame(sd.get('peers', []))
        if not peers_df.empty:
            peers_df.columns = ["Peer Company", "Current Price (INR)", "P/E Ratio", "P/B Ratio"]
            st.dataframe(peers_df, hide_index=True, use_container_width=True)
            
        rate_name = "Ke" if is_bfsi else "WACC"
        st.markdown(f"#### Two-Dimensional Sensitivity Grid ({rate_name} vs <span title=\"The constant rate at which the company's cash flows are assumed to grow forever after the forecast horizon.\">Perpetuity Growth Rate g</span>)", unsafe_allow_html=True)
        st.write(f"Varying discount rate (vertical axis) and terminal growth rate (horizontal axis) to verify valuation safety boundary.")
        grid_data = res.get('sensitivity_grid', {})
        if grid_data:
            grid_df = pd.DataFrame(grid_data).T
            st.dataframe(grid_df, use_container_width=True)

    # Chapter 6: Valuation Field
    with tab6:
        st.markdown("<h3 class='outfit-font'>Chapter 6: Football Field Continuum Metrics</h3>", unsafe_allow_html=True)
        st.write("Summarised comparative continuum showing DCF intrinsic value per share vs market and analyst consensus.")
        
        st.markdown(f"- **<span title=\"The calculated fair value of a single share of stock based on cash flow projections.\">ValuationAI Intrinsic Value per share</span>**: INR {res.get('intrinsic_value'):.2f}", unsafe_allow_html=True)
        st.markdown(f"- **<span title=\"The current trading price of the stock in the public stock market.\">Screener Market Current Price</span>**: INR {sd.get('current_price'):.2f}", unsafe_allow_html=True)
        
        target_val = res.get('consensus_target')
        target_str = f"INR {target_val:.2f}" if target_val is not None else "N/A"
        st.markdown(f"- **<span title=\"The average target price estimated by stock analysts covering this company.\">Consensus Analyst Price Target</span>**: {target_str}", unsafe_allow_html=True)
        
        upside = ((res.get('intrinsic_value') - sd.get('current_price')) / sd.get('current_price')) * 100.0
        st.markdown(f"**<span title=\"The core valuation conclusion outlining whether the stock is undervalued or overvalued.\">Underwriting Thesis</span>**: Valuation model indicates the stock is trading at a **{abs(upside):.2f}% {'Premium' if upside < 0 else 'Discount'}** compared to intrinsic value.", unsafe_allow_html=True)

    # Chapter 7: Solvency & VaR
    with tab7:
        if is_bfsi:
            st.markdown("<h3 class='outfit-font'>Chapter 7: CAMELS Solvency Assessment</h3>", unsafe_allow_html=True)
            cl = res.get('camels_ledger', {})
            st.markdown(f"- **<span title=\"The ratio of a bank's capital to its risk-weighted assets, representing RBI regulatory safety.\">Capital Adequacy Ratio (CAR)</span>:** `{cl.get('capital_adequacy', 0.0):.2f}%` (RBI regulatory min: 9.0% - 12.0%)", unsafe_allow_html=True)
            st.markdown(f"- **<span title=\"Gross Non-Performing Assets divided by gross advances, indicating the percentage of bad/default loans.\">Gross NPA Ratio</span>:** `{cl.get('gross_npa', 0.0):.2f}%` | **<span title=\"Net Non-Performing Assets (Gross NPA minus provisions) divided by net advances.\">Net NPA Ratio</span>:** `{cl.get('net_npa', 0.0):.2f}%`", unsafe_allow_html=True)
            st.markdown(f"- **<span title=\"Current Account and Savings Account deposits as a percentage of total deposits; higher means cheaper funding cost.\">CASA Ratio</span> (Core Deposits Funding):** `{cl.get('casa', 0.0):.2f}%` of total deposit pool", unsafe_allow_html=True)
            st.markdown(f"- **<span title=\"Operating expenses divided by operating income, indicating banking operational efficiency.\">Cost-to-Income Ratio</span> (Management Efficiency):** `{cl.get('cost_income', 0.0):.2f}%` of net revenue", unsafe_allow_html=True)
            st.markdown(f"- **<span title=\"Net income divided by average total assets, indicating how profitably assets are deployed.\">Return on Assets (ROA)</span>:** `{cl.get('roa', 0.0):.2f}%` | **<span title=\"Net income divided by shareholders' equity, indicating profitability of capital.\">Return on Equity (ROE)</span>:** `{cl.get('roe', 0.0):.2f}%`", unsafe_allow_html=True)
            st.markdown(f"**Solvency Status:** `{z_zone}`")
        else:
            st.markdown("<h3 class='outfit-font'>Chapter 7: Credit Risk & Solvency Assessment</h3>", unsafe_allow_html=True)
            z_val = res.get('altman_z_score')
            z_val_str = f"{z_val:.2f}" if z_val is not None else "N/A"
            st.markdown(f"#### <span title=\"A formula predicting the probability that a firm will enter bankruptcy within two years; safe score is > 2.99.\">Altman's Z-Score</span>: **{z_val_str}**", unsafe_allow_html=True)
            st.markdown(f"**Credit Solvency Status:** `{z_zone}`")
            
        st.markdown("#### Historical Monte Carlo Value at Risk (10-Day Horizon)")
        var_95_val = res.get('var_95')
        var_95_str = f"{var_95_val:.2f}%" if var_95_val is not None else "N/A"
        var_99_val = res.get('var_99')
        var_99_str = f"{var_99_val:.2f}%" if var_99_val is not None else "N/A"
        st.markdown(f"- **<span title=\"Value at Risk: the maximum estimated percentage loss in portfolio value over a 10-day horizon at a 95% confidence level.\">95% Confidence Level VaR</span>:** `{var_95_str}` daily returns depreciation probability", unsafe_allow_html=True)
        st.markdown(f"- **<span title=\"Value at Risk: the maximum estimated percentage loss in portfolio value over a 10-day horizon at a 99% confidence level.\">99% Confidence Level VaR</span>:** `{var_99_str}` daily returns depreciation probability", unsafe_allow_html=True)
        
    # Chapter 8: Geopolitical Addendum
    with tab8:
        st.markdown("<h3 class='outfit-font'>Chapter 8: Geopolitical Event-Driven Impact Addendum</h3>", unsafe_allow_html=True)
        st.write(f"- Brent Crude Commodity Shock Flag: **{sd.get('macro_stress_flag')}**")
        st.write(f"- Geopolitical Risk WACC Premium: **{sd.get('macro_overlay_shock_bps'):.0f} bps**")
        
        st.markdown("#### Narrative Analysis Commentary (AD-CoT)")
        st.info(sd.get('narrative_analysis', {}).get('reasoning', 'No narrative comments.'))
        
        if sd.get('optimisation_trace'):
            st.markdown("#### Underwriting Optimization Diagnostic Trace")
            st.warning(sd.get('optimisation_trace'))
            
    # PDF Compilation Trigger
    st.markdown("---")
    st.markdown("<h3 class='outfit-font'>Generate Executive Dossier PDF</h3>", unsafe_allow_html=True)
    
    raw_val = res.get("raw_intrinsic_value")
    if raw_val is None:
        raw_val = res.get("intrinsic_value", 0.0)
        
    if raw_val <= 0:
        st.warning("⚠️ **PDF Dossier Compilation Disabled**: Underwriting dossier compilation is deactivated because the calculated raw intrinsic share value is non-positive. Please adjust sidebar macro parameters to resolve red flags before compiling reports.")
    else:
        def compile_pdf_report():
            with st.spinner("Compiling Tailwind CSS to print-ready PDF using Headless Chromium..."):
                with tempfile.TemporaryDirectory() as temp_dir:
                    pdf_path = os.path.join(temp_dir, f"{symbol}_credit_dossier.pdf")
                    try:
                        report_generator.generate_pdf(sd, res, pdf_path)
                        with open(pdf_path, "rb") as f:
                            return f.read()
                    except Exception as ex:
                        logger.error("Failed to generate PDF dossier for symbol %s: %s", symbol, ex, exc_info=True)
                        st.error(f"Failed to generate PDF: {ex}")
                        raise ex

        st.download_button(
            label="Compile & Download PDF Dossier",
            data=compile_pdf_report,
            file_name=f"{symbol}_credit_dossier.pdf",
            mime="application/pdf",
            use_container_width=True,
            type="primary"
        )
                        
    # Close the blurred overlay div if active
    if symbol_changed or gsec_changed or erp_changed:
        st.markdown('</div>', unsafe_allow_html=True)
