import os
import re
import html
import tempfile
import logging
from typing import Dict, Any
from jinja2 import Template
from playwright.sync_api import sync_playwright

logger = logging.getLogger("ValuationAI")

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>ValuationAI Corporate Credit Dossier - {{ state.company_name }}</title>
    <!-- Google Fonts -->
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <!-- Tailwind CSS via CDN -->
    <script src="https://cdn.tailwindcss.com"></script>
    <script>
        tailwind.config = {
            theme: {
                extend: {
                    fontFamily: {
                        sans: ['Inter', 'sans-serif'],
                        outfit: ['Outfit', 'sans-serif'],
                    },
                    colors: {
                        slate: {
                            850: '#1e293b',
                            950: '#020617',
                        },
                        navy: {
                            50: '#f0f4f8',
                            100: '#dbeafe',
                            600: '#1d4ed8',
                            800: '#1e40af',
                            900: '#1e3a8a',
                            950: '#172554',
                        }
                    }
                }
            }
        }
    </script>
    <style>
        @page {
            size: A4 landscape;
            margin: 0;
        }
        .chapter-container {
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            padding: 3rem;
            box-sizing: border-box;
            max-width: 76rem !important;
            margin: 2rem auto !important;
        }
        @media print {
            body {
                background-color: #ffffff;
                color: #000000;
            }
            .page-break {
                page-break-before: always;
                break-before: page;
            }
            .no-print {
                display: none;
            }
            .chapter-container {
                min-height: 0 !important;
                height: 100% !important;
                page-break-inside: avoid !important;
                page-break-after: always !important;
                break-after: page !important;
                padding: 2.2rem !important;
                margin: 0 !important;
                border: none !important;
                box-shadow: none !important;
                max-width: 100% !important;
                width: 100% !important;
            }
            .chapter-container:last-of-type {
                page-break-after: avoid !important;
                break-after: avoid !important;
            }
        }
    </style>
</head>
<body class="bg-slate-50 text-slate-900 font-sans antialiased">

    <!-- CHAPTER 1: PROFILE & DUPONT ANALYSIS -->
    <div class="chapter-container bg-white shadow-xl max-w-5xl mx-auto my-8 border border-slate-100">
        <div>
            <!-- Header -->
            <div class="flex justify-between items-start border-b-2 border-navy-900 pb-6 mb-8">
                <div>
                    <h1 class="text-4xl font-extrabold text-navy-950 font-outfit uppercase tracking-tight">{{ state.company_name }}</h1>
                    <p class="text-slate-500 font-medium text-xs mt-1">Symbol: <span class="font-bold text-navy-900">{{ state.symbol }}</span> | Sector: <span class="font-bold text-navy-900">{{ state.sector }}</span> | Industry: <span class="font-bold text-navy-900">{{ state.industry }}</span> | Sub-Industry: <span class="font-bold text-navy-900">{{ state.sub_industry }}</span></p>
                </div>
                <div class="text-right">
                    <span class="bg-navy-900 text-white text-xs font-semibold px-3 py-1 rounded-full uppercase tracking-wider">Institution-Grade Dossier</span>
                    <p class="text-xs text-slate-400 mt-2">ValuationAI Underwriting Engine</p>
                </div>
            </div>

            <!-- Profile Overview -->
            <div class="grid grid-cols-3 gap-6 mb-8">
                <div class="bg-gradient-to-br from-navy-900 to-navy-950 text-white p-6 rounded-lg shadow-sm">
                    <p class="text-xs text-navy-100 uppercase tracking-wider font-semibold">Current Price</p>
                    <p class="text-3xl font-extrabold font-outfit mt-1">INR {{ "%.2f"|format(state.current_price) }}</p>
                </div>
                <div class="bg-navy-50 p-6 rounded-lg border border-navy-100">
                    <p class="text-xs text-slate-500 uppercase tracking-wider font-semibold">Market Cap</p>
                    <p class="text-2xl font-bold text-navy-950 font-outfit mt-1">INR {{ "{:,.2f}".format(state.market_cap) }} Cr</p>
                </div>
                <div class="bg-navy-50 p-6 rounded-lg border border-navy-100">
                    <p class="text-xs text-slate-500 uppercase tracking-wider font-semibold">G-Sec 10Y Yield</p>
                    <p class="text-2xl font-bold text-navy-950 font-outfit mt-1">{{ "%.2f"|format(state.g_sec_yield * 100) }}%</p>
                </div>
            </div>

            <!-- Chapter 1 Section -->
            {% if state.sector_type == 'bfsi' %}
            <h2 class="text-2xl font-bold text-navy-950 font-outfit mb-4 border-l-4 border-navy-900 pl-3">Chapter 1: One-Page Profile & Sector-Specific Analysis Matrix</h2>
            <p class="text-slate-600 mb-6 text-sm leading-relaxed">
                The Banking Sector Matrix decomposes the operating parameters evaluating Net Interest Margin (NIM), Return on Assets (ROA), and Yield-to-Cost Spread metrics over a trailing 3-year historical timeline.
            </p>

            <div class="overflow-x-auto">
                <table class="min-w-full divide-y divide-slate-200">
                    <thead class="bg-navy-950 text-white text-xs font-semibold uppercase tracking-wider">
                        <tr>
                            <th class="px-6 py-4 text-left">Financial Year</th>
                            <th class="px-6 py-4 text-right">Net Interest Margin (NIM %)</th>
                            <th class="px-6 py-4 text-right">Return on Assets (ROA %)</th>
                            <th class="px-6 py-4 text-right">Yield-to-Cost Spread (%)</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-100 text-sm font-medium">
                        {% for row in results.dupont_matrix %}
                        <tr class="hover:bg-slate-50">
                            <td class="px-6 py-4 text-slate-900">{{ row.year }}</td>
                            <td class="px-6 py-4 text-right text-navy-950 font-bold bg-navy-50/50">{{ "%.2f"|format(row.nim) }}%</td>
                            <td class="px-6 py-4 text-right text-slate-600">{{ "%.2f"|format(row.roa) }}%</td>
                            <td class="px-6 py-4 text-right text-slate-600">{{ "%.2f"|format(row.spread) }}%</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
            {% else %}
            <h2 class="text-2xl font-bold text-navy-950 font-outfit mb-4 border-l-4 border-navy-900 pl-3">Chapter 1: One-Page Profile & 3-Tier DuPont Matrix</h2>
            <p class="text-slate-600 mb-6 text-sm leading-relaxed">
                The 3-Tier DuPont Analysis decomposes Return on Equity (ROE) to evaluate the operating efficiency (Profit Margin), asset utilisation (Asset Turnover), and financial leverage (Equity Multiplier) of the firm over a trailing 3-year historical timeline.
            </p>

            <div class="overflow-x-auto">
                <table class="min-w-full divide-y divide-slate-200">
                    <thead class="bg-navy-950 text-white text-xs font-semibold uppercase tracking-wider">
                        <tr>
                            <th class="px-6 py-4 text-left">Financial Year</th>
                            <th class="px-6 py-4 text-right">Net Profit Margin (%)</th>
                            <th class="px-6 py-4 text-right">Asset Turnover (x)</th>
                            <th class="px-6 py-4 text-right">Equity Multiplier (x)</th>
                            <th class="px-6 py-4 text-right bg-navy-900">Return on Equity (%)</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-100 text-sm font-medium">
                        {% for row in results.dupont_matrix %}
                        <tr class="hover:bg-slate-50">
                            <td class="px-6 py-4 text-slate-900">{{ row.year }}</td>
                            <td class="px-6 py-4 text-right text-slate-600">{{ "%.2f"|format(row.profit_margin) }}%</td>
                            <td class="px-6 py-4 text-right text-slate-600">{{ "%.2f"|format(row.asset_turnover) }}x</td>
                            <td class="px-6 py-4 text-right text-slate-600">{{ "%.2f"|format(row.equity_multiplier) }}x</td>
                            <td class="px-6 py-4 text-right text-navy-950 font-bold bg-navy-50/50">{{ "%.2f"|format(row.roe) }}%</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
            {% endif %}

            {% if state.sector_type == 'pharma_life' %}
            <div class="mt-6 p-4 bg-red-50/40 border border-red-100 rounded-lg">
                <h3 class="font-bold text-red-950 text-xs uppercase tracking-wider mb-2">Pharma Track: R&D Capitalization</h3>
                <ul class="text-xs text-slate-700 space-y-1">
                    <li>Latest Annual R&D Expenditure: <strong class="text-navy-950">INR {{ "{:,.2f}".format(results.rd_expense / 10000000.0) }} Cr</strong> (capitalized back to EBIT to compute adjusted NOPAT)</li>
                    <li>Capitalized unamortized R&D asset base (Invested Capital): <strong class="text-navy-950">INR {{ "{:,.2f}".format(results.rd_asset_base / 10000000.0) }} Cr</strong> (added to Equity Value)</li>
                </ul>
            </div>
            {% elif state.sector_type == 'tech_services' %}
            <div class="mt-6 p-4 bg-indigo-50/40 border border-indigo-100 rounded-lg">
                <h3 class="font-bold text-indigo-950 text-xs uppercase tracking-wider mb-2">Tech Services Track: SG&A & Human Capital</h3>
                <ul class="text-xs text-slate-700 space-y-1">
                    <li>Latest SG&A / Marketing Expenditure: <strong class="text-navy-950">INR {{ "{:,.2f}".format(results.sga_expense / 10000000.0) }} Cr</strong></li>
                    <li>Estimated Human Capital Operating Run-rate: <strong class="text-navy-950">INR {{ "{:,.2f}".format(results.human_capital_cost / 10000000.0) }} Cr</strong> (monitored for projection safety)</li>
                </ul>
            </div>
            {% endif %}
        </div>
        <!-- Footer -->
        <div class="flex justify-between items-center border-t border-slate-100 pt-4 mt-8 text-xs text-slate-400 font-medium">
            <span>ValuationAI Credit Surveillance Report</span>
            <span>Page 1 of 8</span>
        </div>
    </div>

    <!-- CHAPTER 2: BALANCE SHEET & COMMON-SIZE TABLES -->
    <div class="chapter-container bg-white shadow-xl max-w-5xl mx-auto my-8 border border-slate-100">
        <div>
            <div class="flex justify-between items-center border-b border-slate-200 pb-4 mb-6">
                <span class="text-sm font-bold text-navy-900 font-outfit uppercase tracking-wider">Chapter 2: Ingested Balance Sheets</span>
                <span class="text-xs text-slate-400 font-medium">Symbol: {{ state.symbol }}</span>
            </div>

            <h2 class="text-2xl font-bold text-navy-950 font-outfit mb-4 border-l-4 border-navy-900 pl-3">Chapter 2: 10-Year Ingestion Balance Sheets & Common-Size Tables</h2>
            <p class="text-slate-600 mb-6 text-sm leading-relaxed">
                Vertical Common-Size Statements represent each balance sheet asset and liability item as a percentage of Total Assets / Total Liabilities. All absolute values below are represented in <strong>INR Crores</strong> (normalised from Screener raw values).
            </p>

            <div class="overflow-x-auto">
                <table class="min-w-full divide-y divide-slate-200 text-xs">
                    <thead class="bg-navy-950 text-white font-semibold">
                        <tr>
                            <th class="px-4 py-3 text-left">Balance Sheet Metric (Cr)</th>
                            {% for yr in state.financials.balance_sheet._years[-5:] %}
                            <th class="px-4 py-3 text-right">{{ yr }}</th>
                            {% endfor %}
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-100 font-medium">
                        {% for metric, year_vals in state.financials.balance_sheet.items() %}
                        {% if metric != "_years" %}
                        <tr class="hover:bg-slate-50">
                            <td class="px-4 py-3 text-slate-900 font-semibold">{{ metric }}</td>
                            {% for yr in state.financials.balance_sheet._years[-5:] %}
                            <td class="px-4 py-3 text-right text-slate-600">
                                {{ "{:,.1f}".format(year_vals[yr] / 10000000.0) if yr in year_vals else "-" }}
                            </td>
                            {% endfor %}
                        </tr>
                        {% endif %}
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
        <div class="flex justify-between items-center border-t border-slate-100 pt-4 mt-8 text-xs text-slate-400 font-medium">
            <span>ValuationAI Credit Surveillance Report</span>
            <span>Page 2 of 8</span>
        </div>
    </div>

    <!-- CHAPTER 3: EXPLICIT FREE CASH FLOW PROJECTIONS -->
    <div class="chapter-container bg-white shadow-xl mx-auto my-8 border border-slate-100">
        <div>
            {% if state.sector_type == 'bfsi' %}
            <div class="flex justify-between items-center border-b border-slate-200 pb-4 mb-6">
                <span class="text-sm font-bold text-navy-900 font-outfit uppercase tracking-wider">Chapter 3: FCFE Horizon Projections</span>
                <span class="text-xs text-slate-400 font-medium">Symbol: {{ state.symbol }}</span>
            </div>

            <h2 class="text-2xl font-bold text-navy-950 font-outfit mb-4 border-l-4 border-navy-900 pl-3">Chapter 3: Explicit Free Cash Flow to Equity (FCFE) Horizon Columns</h2>
            <p class="text-slate-600 mb-6 text-sm leading-relaxed">
                Free Cash Flow to Equity (FCFE) projections are modelled under a mid-year discounting convention (t - 0.5) using banking metrics. Depreciation is added back, and reinvestment blocks and regulatory capital expansion are deducted.
            </p>

            <div class="overflow-x-auto">
                <table class="min-w-full divide-y divide-slate-200 text-xs">
                    <thead class="bg-navy-950 text-white font-semibold">
                        <tr>
                            <th class="px-4 py-3 text-left">Projection Period</th>
                            {% for p in results.explicit_forecast_flows %}
                            <th class="px-4 py-3 text-right">Year {{ p.year_index }}</th>
                            {% endfor %}
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-100 font-medium">
                        <tr class="hover:bg-slate-50">
                            <td class="px-4 py-3 text-slate-900 font-semibold">Projected Net Profit (Cr)</td>
                            {% for p in results.explicit_forecast_flows %}
                            <td class="px-4 py-3 text-right text-slate-600">{{ "{:,.1f}".format(p.sales / 10000000.0) }}</td>
                            {% endfor %}
                        </tr>
                        <tr class="hover:bg-slate-50">
                            <td class="px-4 py-3 text-slate-900 font-semibold">Regulatory Capital Change (Cr)</td>
                            {% for p in results.explicit_forecast_flows %}
                            <td class="px-4 py-3 text-right text-slate-600">{{ "{:,.1f}".format(p.ebit / 10000000.0) }}</td>
                            {% endfor %}
                        </tr>
                        <tr class="hover:bg-slate-50 bg-navy-50/20">
                            <td class="px-4 py-3 text-navy-950 font-bold">Levered FCFE (Cr)</td>
                            {% for p in results.explicit_forecast_flows %}
                            <td class="px-4 py-3 text-right text-navy-900 font-bold">{{ "{:,.1f}".format(p.fcff / 10000000.0) }}</td>
                            {% endfor %}
                        </tr>
                        <tr class="hover:bg-slate-50">
                            <td class="px-4 py-3 text-slate-900 font-semibold">Discount Factor (Mid-Year Ke)</td>
                            {% for p in results.explicit_forecast_flows %}
                            <td class="px-4 py-3 text-right text-slate-500">{{ "%.4f"|format(p.discount_factor) }}</td>
                            {% endfor %}
                        </tr>
                        <tr class="hover:bg-slate-50 bg-navy-50/40">
                            <td class="px-4 py-3 text-navy-950 font-bold">PV of FCFE (Cr)</td>
                            {% for p in results.explicit_forecast_flows %}
                            <td class="px-4 py-3 text-right text-navy-950 font-bold">{{ "{:,.1f}".format(p.pv_fcff / 10000000.0) }}</td>
                            {% endfor %}
                        </tr>
                    </tbody>
                </table>
            </div>

            <div class="mt-8 bg-slate-50 p-4 rounded-lg border border-slate-100">
                <h4 class="text-xs font-semibold text-slate-500 uppercase tracking-wider">FCFE Present Value Aggregate</h4>
                <div class="grid grid-cols-2 gap-4 mt-2">
                    <div>
                        <p class="text-xs text-slate-400">Sum of PV of Explicit FCFE Flows:</p>
                        <p class="text-lg font-bold text-navy-950">INR {{ "{:,.2f}".format(results.pv_explicit_flows / 10000000.0) }} Cr</p>
                    </div>
                    <div>
                        <p class="text-xs text-slate-400">PV of Terminal Value (Gordon Capped at {{ "%.2f"|format(state.perpetuity_growth_rate*100) }}%):</p>
                        <p class="text-lg font-bold text-navy-950">INR {{ "{:,.2f}".format(results.pv_terminal_value / 10000000.0) }} Cr</p>
                    </div>
                </div>
            </div>
            {% else %}
            <div class="flex justify-between items-center border-b border-slate-200 pb-4 mb-6">
                <span class="text-sm font-bold text-navy-900 font-outfit uppercase tracking-wider">Chapter 3: FCFF Horizon Projections</span>
                <span class="text-xs text-slate-400 font-medium">Symbol: {{ state.symbol }}</span>
            </div>

            <h2 class="text-2xl font-bold text-navy-950 font-outfit mb-4 border-l-4 border-navy-900 pl-3">Chapter 3: Explicit Free Cash Flow (FCFF) Horizon Columns</h2>
            <p class="text-slate-600 mb-6 text-sm leading-relaxed">
                Free Cash Flow to Firm (FCFF) projections are modelled under a mid-year discounting convention (t - 0.5) to reflect realistic intra-year corporate cash flows rather than end-of-year cash receipts. Projections are scaled dynamically based on sector profile.
            </p>

            <div class="overflow-x-auto">
                <table class="min-w-full divide-y divide-slate-200 text-xs">
                    <thead class="bg-navy-950 text-white font-semibold">
                        <tr>
                            <th class="px-4 py-3 text-left">Projection Period</th>
                            {% for p in results.explicit_forecast_flows %}
                            <th class="px-4 py-3 text-right">Year {{ p.year_index }}</th>
                            {% endfor %}
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-100 font-medium">
                        <tr class="hover:bg-slate-50">
                            <td class="px-4 py-3 text-slate-900 font-semibold">Projected Sales (Cr)</td>
                            {% for p in results.explicit_forecast_flows %}
                            <td class="px-4 py-3 text-right text-slate-600">{{ "{:,.1f}".format(p.sales / 10000000.0) }}</td>
                            {% endfor %}
                        </tr>
                        <tr class="hover:bg-slate-50">
                            <td class="px-4 py-3 text-slate-900 font-semibold">Projected EBIT (Cr)</td>
                            {% for p in results.explicit_forecast_flows %}
                            <td class="px-4 py-3 text-right text-slate-600">{{ "{:,.1f}".format(p.ebit / 10000000.0) }}</td>
                            {% endfor %}
                        </tr>
                        <tr class="hover:bg-slate-50 bg-navy-50/20">
                            <td class="px-4 py-3 text-navy-950 font-bold">Unlevered FCFF (Cr)</td>
                            {% for p in results.explicit_forecast_flows %}
                            <td class="px-4 py-3 text-right text-navy-900 font-bold">{{ "{:,.1f}".format(p.fcff / 10000000.0) }}</td>
                            {% endfor %}
                        </tr>
                        <tr class="hover:bg-slate-50">
                            <td class="px-4 py-3 text-slate-900 font-semibold">Discount Factor (Mid-Year)</td>
                            {% for p in results.explicit_forecast_flows %}
                            <td class="px-4 py-3 text-right text-slate-500">{{ "%.4f"|format(p.discount_factor) }}</td>
                            {% endfor %}
                        </tr>
                        <tr class="hover:bg-slate-50 bg-navy-50/40">
                            <td class="px-4 py-3 text-navy-950 font-bold">PV of FCFF (Cr)</td>
                            {% for p in results.explicit_forecast_flows %}
                            <td class="px-4 py-3 text-right text-navy-950 font-bold">{{ "{:,.1f}".format(p.pv_fcff / 10000000.0) }}</td>
                            {% endfor %}
                        </tr>
                    </tbody>
                </table>
            </div>

            <div class="mt-8 bg-slate-50 p-4 rounded-lg border border-slate-100">
                <h4 class="text-xs font-semibold text-slate-500 uppercase tracking-wider">DCF Present Value Aggregate</h4>
                <div class="grid grid-cols-2 gap-4 mt-2">
                    <div>
                        <p class="text-xs text-slate-400">Sum of PV of Explicit Cash Flows:</p>
                        <p class="text-lg font-bold text-navy-950">INR {{ "{:,.2f}".format(results.pv_explicit_flows / 10000000.0) }} Cr</p>
                    </div>
                    <div>
                        <p class="text-xs text-slate-400">PV of Terminal Value (Gordon Capped at {{ "%.2f"|format(state.perpetuity_growth_rate*100) }}%):</p>
                        <p class="text-lg font-bold text-navy-950">INR {{ "{:,.2f}".format(results.pv_terminal_value / 10000000.0) }} Cr</p>
                    </div>
                </div>
            </div>
            {% endif %}
        </div>
        <div class="flex justify-between items-center border-t border-slate-100 pt-4 mt-8 text-xs text-slate-400 font-medium">
            <span>ValuationAI Credit Surveillance Report</span>
            <span>Page 3 of 8</span>
        </div>
    </div>

    <!-- CHAPTER 4: COST OF CAPITAL (WACC) CONSTRUCTION LEDGER -->
    <div class="chapter-container bg-white shadow-xl max-w-5xl mx-auto my-8 border border-slate-100">
        <div>
            {% if state.sector_type == 'bfsi' %}
            <div class="flex justify-between items-center border-b border-slate-200 pb-4 mb-6">
                <span class="text-sm font-bold text-navy-900 font-outfit uppercase tracking-wider">Chapter 4: Cost of Equity Hurdle Ledger</span>
                <span class="text-xs text-slate-400 font-medium">Symbol: {{ state.symbol }}</span>
            </div>

            <h2 class="text-2xl font-bold text-navy-950 font-outfit mb-4 border-l-4 border-navy-900 pl-3">Chapter 4: Cost of Equity Hurdle Rate Ledger</h2>
            <p class="text-slate-600 mb-6 text-sm leading-relaxed">
                Since enterprise WACC has no valid financial meaning for banking deposit structures, we employ the risk-adjusted Cost of Equity (K<sub>e</sub>) as the sole hurdle discounting rate.
            </p>

            <div class="grid grid-cols-2 gap-8 mt-6">
                <!-- Parameters Table -->
                <div class="border border-slate-200 rounded-lg p-6 bg-slate-50/50">
                    <h3 class="font-bold text-navy-950 font-outfit text-sm uppercase tracking-wider border-b border-slate-200 pb-2 mb-4">CAPM Inputs</h3>
                    <ul class="space-y-3 text-sm">
                        <li class="flex justify-between"><span class="text-slate-500">Risk-Free Rate (R<sub>f</sub>):</span> <span class="font-semibold text-slate-900">{{ "%.2f"|format(state.g_sec_yield * 100) }}%</span></li>
                        <li class="flex justify-between"><span class="text-slate-500">Beta (β):</span> <span class="font-semibold text-slate-900">{{ "%.2f"|format(state.beta) }}</span></li>
                        <li class="flex justify-between"><span class="text-slate-500">Equity Risk Premium (ERP):</span> <span class="font-semibold text-slate-900">{{ "%.2f"|format(state.erp * 100) }}%</span></li>
                        <li class="flex justify-between border-t border-slate-200 pt-2"><span class="text-navy-900 font-semibold">Base Cost of Equity (K<sub>e</sub>):</span> <span class="font-bold text-navy-950">{{ "%.2f"|format(results.ke) }}%</span></li>
                    </ul>
                </div>
                
                <!-- Hurdle Adjustments -->
                <div class="border border-slate-200 rounded-lg p-6 bg-slate-50/50">
                    <h3 class="font-bold text-navy-950 font-outfit text-sm uppercase tracking-wider border-b border-slate-200 pb-2 mb-4">Hurdle Rate Construction</h3>
                    <ul class="space-y-3 text-sm">
                        <li class="flex justify-between"><span class="text-slate-500">Base Cost of Equity (K<sub>e</sub>):</span> <span class="font-semibold text-slate-900">{{ "%.2f"|format(results.ke) }}%</span></li>
                        <li class="flex justify-between text-amber-700"><span class="font-semibold">Qualitative Risk Alpha Adjustment (α):</span> <span class="font-bold">{{ "%.0f"|format(state.narrative_alpha_bps + state.macro_overlay_shock_bps) }} bps</span></li>
                        <li class="flex justify-between border-t-2 border-navy-900 pt-2 text-navy-950"><span class="font-bold">Adjusted Cost of Equity Hurdle Rate:</span> <span class="font-extrabold text-lg text-navy-900">{{ "%.2f"|format(results.wacc_adjusted) }}%</span></li>
                    </ul>
                </div>
            </div>
            {% else %}
            <div class="flex justify-between items-center border-b border-slate-200 pb-4 mb-6">
                <span class="text-sm font-bold text-navy-900 font-outfit uppercase tracking-wider">Chapter 4: Cost of Capital Ledger</span>
                <span class="text-xs text-slate-400 font-medium">Symbol: {{ state.symbol }}</span>
            </div>

            <h2 class="text-2xl font-bold text-navy-950 font-outfit mb-4 border-l-4 border-navy-900 pl-3">Chapter 4: Cost of Capital (WACC) Construction Ledger</h2>
            <p class="text-slate-600 mb-6 text-sm leading-relaxed">
                The Capital Asset Pricing Model (CAPM) is applied to formulate the cost of equity. We incorporate dynamic overrides: qualitative credit adjustments (α) from filings (Intern B) and macro stress overlays (Intern D).
            </p>

            <div class="grid grid-cols-2 gap-8 mt-6">
                <!-- Parameters Table -->
                <div class="border border-slate-200 rounded-lg p-6 bg-slate-50/50">
                    <h3 class="font-bold text-navy-950 font-outfit text-sm uppercase tracking-wider border-b border-slate-200 pb-2 mb-4">CAPM Inputs</h3>
                    <ul class="space-y-3 text-sm">
                        <li class="flex justify-between"><span class="text-slate-500">Risk-Free Rate (R<sub>f</sub>):</span> <span class="font-semibold text-slate-900">{{ "%.2f"|format(state.g_sec_yield * 100) }}%</span></li>
                        <li class="flex justify-between"><span class="text-slate-500">Beta (β):</span> <span class="font-semibold text-slate-900">{{ "%.2f"|format(state.beta) }}</span></li>
                        <li class="flex justify-between"><span class="text-slate-500">Equity Risk Premium (ERP):</span> <span class="font-semibold text-slate-900">{{ "%.2f"|format(state.erp * 100) }}%</span></li>
                        <li class="flex justify-between border-t border-slate-200 pt-2"><span class="text-navy-900 font-semibold">Cost of Equity (K<sub>e</sub>):</span> <span class="font-bold text-navy-950">{{ "%.2f"|format(results.ke) }}%</span></li>
                    </ul>
                </div>
                
                <!-- Leverage Structure -->
                <div class="border border-slate-200 rounded-lg p-6 bg-slate-50/50">
                    <h3 class="font-bold text-navy-950 font-outfit text-sm uppercase tracking-wider border-b border-slate-200 pb-2 mb-4">WACC Building Ledger</h3>
                    <ul class="space-y-3 text-sm">
                        <li class="flex justify-between"><span class="text-slate-500">Pre-tax Cost of Debt (K<sub>d</sub>):</span> <span class="font-semibold text-slate-900">{{ "%.2f"|format(results.kd) }}%</span></li>
                        <li class="flex justify-between"><span class="text-slate-500">Borrowings (Debt):</span> <span class="font-semibold text-slate-900">INR {{ "{:,.1f}".format(results.debt_val / 10000000.0) }} Cr</span></li>
                        <li class="flex justify-between"><span class="text-slate-500">Shareholder Equity:</span> <span class="font-semibold text-slate-900">INR {{ "{:,.1f}".format(results.equity_value / 10000000.0) }} Cr</span></li>
                        <li class="flex justify-between border-t border-slate-200 pt-2"><span class="text-slate-500">WACC (Unadjusted):</span> <span class="font-bold text-slate-900">{{ "%.2f"|format(results.wacc_unadjusted) }}%</span></li>
                        <li class="flex justify-between text-amber-700"><span class="font-semibold">Qualitative Risk Alpha Adjustment (α):</span> <span class="font-bold">{{ "%.0f"|format(state.narrative_alpha_bps + state.macro_overlay_shock_bps) }} bps</span></li>
                        <li class="flex justify-between border-t-2 border-navy-900 pt-2 text-navy-950"><span class="font-bold">WACC (Adjusted / Discount Rate):</span> <span class="font-extrabold text-lg text-navy-900">{{ "%.2f"|format(results.wacc_adjusted) }}%</span></li>
                    </ul>
                </div>
            </div>
            {% endif %}
        </div>
        <div class="flex justify-between items-center border-t border-slate-100 pt-4 mt-8 text-xs text-slate-400 font-medium">
            <span>ValuationAI Credit Surveillance Report</span>
            <span>Page 4 of 8</span>
        </div>
    </div>

    <!-- CHAPTER 5: COMPARATIVE COMPANY VALUATION & SENSITIVITY GRID -->
    <div class="chapter-container bg-white shadow-xl max-w-5xl mx-auto my-8 border border-slate-100">
        <div>
            <div class="flex justify-between items-center border-b border-slate-200 pb-4 mb-6">
                <span class="text-sm font-bold text-navy-900 font-outfit uppercase tracking-wider">Chapter 5: Comparable Company & Sensitivity Grid</span>
                <span class="text-xs text-slate-400 font-medium">Symbol: {{ state.symbol }}</span>
            </div>

            <h2 class="text-2xl font-bold text-navy-950 font-outfit mb-4 border-l-4 border-navy-900 pl-3">Chapter 5: Comparable Company Valuation & Sensitivity Grid</h2>
            
            <div class="mb-6">
                <h3 class="font-bold text-navy-950 font-outfit text-sm uppercase tracking-wider mb-3">Comparable Peer Comparable Array</h3>
                <div class="overflow-x-auto">
                    <table class="min-w-full divide-y divide-slate-200 text-xs">
                        <thead class="bg-navy-950 text-white font-semibold">
                            <tr>
                                <th class="px-4 py-3 text-left">Peer Company</th>
                                <th class="px-4 py-3 text-right">Current Price (INR)</th>
                                <th class="px-4 py-3 text-right">P/E Multiple</th>
                                <th class="px-4 py-3 text-right">P/B Multiple</th>
                            </tr>
                        </thead>
                        <tbody class="divide-y divide-slate-100 font-medium">
                            {% for peer in state.peers[:5] %}
                            <tr class="hover:bg-slate-50">
                                <td class="px-4 py-3 text-slate-900 font-semibold">{{ peer.name }}</td>
                                <td class="px-4 py-3 text-right text-slate-600">INR {{ peer.price }}</td>
                                <td class="px-4 py-3 text-right text-slate-600">{{ peer.pe }}x</td>
                                <td class="px-4 py-3 text-right text-slate-600">{{ peer.pb }}x</td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>

            <div>
                <h3 class="font-bold text-navy-950 font-outfit text-sm uppercase tracking-wider mb-3">Two-Dimensional Sensitivity Matrix (Intrinsic Value vs {% if state.sector_type == 'bfsi' %}Ke{% else %}WACC{% endif %} & g)</h3>
                <p class="text-xs text-slate-500 mb-3 leading-relaxed">
                    Sensitivity matrix displaying estimated share price (INR) as a function of the {% if state.sector_type == 'bfsi' %}Cost of Equity (Ke){% else %}discount rate (WACC){% endif %} on the vertical axis and the perpetuity growth rate (g) on the horizontal axis.
                </p>
                <div class="overflow-x-auto">
                    <table class="min-w-full border border-slate-200 text-xs">
                        <thead class="bg-navy-950 text-white font-semibold">
                            <tr>
                                <th class="border border-slate-200 px-4 py-3 text-left">
                                    {% if state.sector_type == 'bfsi' %}
                                        Cost of Equity (Ke) \ g
                                    {% else %}
                                        WACC \ g
                                    {% endif %}
                                </th>
                                {% for g_lbl in results.sensitivity_grid[results.sensitivity_grid.keys()|first].keys() %}
                                <th class="border border-slate-200 px-4 py-3 text-right">{{ g_lbl }}</th>
                                {% endfor %}
                            </tr>
                        </thead>
                        <tbody class="font-medium text-slate-600">
                            {% for w_lbl, g_map in results.sensitivity_grid.items() %}
                            <tr>
                                <td class="border border-slate-200 px-4 py-3 text-left font-bold text-navy-950 bg-slate-50">{{ w_lbl }}</td>
                                {% for g_lbl, val in g_map.items() %}
                                <td class="border border-slate-200 px-4 py-3 text-right font-bold {% if w_lbl == '%.2f%%'|format(results.wacc_adjusted) and g_lbl == '%.2f%%'|format(state.perpetuity_growth_rate*100) %} bg-navy-100 text-navy-950 {% endif %}">
                                    INR {{ val }}
                                </td>
                                {% endfor %}
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
        <div class="flex justify-between items-center border-t border-slate-100 pt-4 mt-8 text-xs text-slate-400 font-medium">
            <span>ValuationAI Credit Surveillance Report</span>
            <span>Page 5 of 8</span>
        </div>
    </div>

    <!-- CHAPTER 6: FOOTBALL FIELD METRICS & THESIS DASHBOARD -->
    <div class="chapter-container bg-white shadow-xl max-w-5xl mx-auto my-8 border border-slate-100">
        <div>
            <div class="flex justify-between items-center border-b border-slate-200 pb-4 mb-6">
                <span class="text-sm font-bold text-navy-900 font-outfit uppercase tracking-wider">Chapter 6: Valuation Football Field</span>
                <span class="text-xs text-slate-400 font-medium">Symbol: {{ state.symbol }}</span>
            </div>

            <h2 class="text-2xl font-bold text-navy-950 font-outfit mb-4 border-l-4 border-navy-900 pl-3">Chapter 6: Football Field Continuum Metrics & Synthesized Investment Thesis</h2>
            
            <div class="grid grid-cols-2 gap-8 mt-6">
                <!-- Valuation Ranges -->
                <div class="border border-slate-200 rounded-lg p-6 bg-slate-50/50">
                    <h3 class="font-bold text-navy-950 font-outfit text-sm uppercase tracking-wider border-b border-slate-200 pb-2 mb-4">Football Field Continuum Ranges</h3>
                    <ul class="space-y-4 text-sm font-medium">
                        <li>
                            <div class="flex justify-between mb-1"><span class="text-slate-500">ValuationAI DCF Intrinsic Value:</span> <span class="text-navy-900 font-bold">INR {{ "%.2f"|format(results.intrinsic_value) }}</span></div>
                            <div class="h-2 w-full bg-slate-200 rounded-full overflow-hidden">
                                <div class="h-full bg-navy-900" style="width: 75%"></div>
                            </div>
                        </li>
                        <li>
                            <div class="flex justify-between mb-1"><span class="text-slate-500">Market Current Price:</span> <span class="text-slate-900 font-bold">INR {{ "%.2f"|format(state.current_price) }}</span></div>
                            <div class="h-2 w-full bg-slate-200 rounded-full overflow-hidden">
                                <div class="h-full bg-slate-600" style="width: 55%"></div>
                            </div>
                        </li>
                        <li>
                            <div class="flex justify-between mb-1"><span class="text-slate-500">Analyst Consensus Target:</span> <span class="text-slate-900 font-bold">{% if results.consensus_target %}INR {{ "%.2f"|format(results.consensus_target) }}{% else %}N/A{% endif %}</span></div>
                            <div class="h-2 w-full bg-slate-200 rounded-full overflow-hidden">
                                <div class="h-full bg-indigo-700" style="width: {% if results.consensus_target %}80%{% else %}0%{% endif %}"></div>
                            </div>
                        </li>
                    </ul>
                </div>

                <!-- Investment Thesis -->
                <div class="border border-slate-200 rounded-lg p-6 bg-slate-50/50 flex flex-col justify-between">
                    <div>
                        <h3 class="font-bold text-navy-950 font-outfit text-sm uppercase tracking-wider border-b border-slate-200 pb-2 mb-4">Synthesized Underwriting Thesis</h3>
                        <p class="text-sm text-slate-600 leading-relaxed">
                            Based on a dynamic cost of capital profile (WACC: {{ "%.2f"|format(results.wacc_adjusted) }}%), our quantitative model estimates the intrinsic value of {{ state.company_name }} at <strong>INR {{ "%.2f"|format(results.intrinsic_value) }} per share</strong>. 
                            Compared against the market price of <strong>INR {{ "%.2f"|format(state.current_price) }}</strong>, the stock trades at a 
                            {% if results.intrinsic_value > state.current_price %} 
                            <span class="text-green-700 font-bold">discount of {{ "%.2f"|format((1 - state.current_price/results.intrinsic_value)*100) }}%</span>, indicating potential margin of safety.
                            {% else %}
                            <span class="text-red-700 font-bold">premium of {{ "%.2f"|format((state.current_price/results.intrinsic_value - 1)*100) }}%</span>, representing a tight margin of safety under macro stress.
                            {% endif %}
                        </p>
                    </div>
                    <div class="mt-4 border-t border-slate-200 pt-4">
                        <div class="flex justify-between items-center">
                            <span class="text-xs text-slate-500 font-semibold uppercase tracking-wider">Convergence Gap Variance:</span>
                            <span class="text-sm font-bold text-navy-950">{% if results.gap_pct is not none %}{{ "%.2f"|format(results.gap_pct) }}%{% else %}N/A{% endif %}</span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        <div class="flex justify-between items-center border-t border-slate-100 pt-4 mt-8 text-xs text-slate-400 font-medium">
            <span>ValuationAI Credit Surveillance Report</span>
            <span>Page 6 of 8</span>
        </div>
    </div>

    <!-- CHAPTER 7: CREDIT RISK ASSESSMENT -->
    <div class="chapter-container bg-white shadow-xl max-w-5xl mx-auto my-8 border border-slate-100">
        <div>
            <div class="flex justify-between items-center border-b border-slate-200 pb-4 mb-6">
                <span class="text-sm font-bold text-navy-900 font-outfit uppercase tracking-wider">Chapter 7: Credit Risk & Solvency</span>
                <span class="text-xs text-slate-400 font-medium">Symbol: {{ state.symbol }}</span>
            </div>

            {% if state.sector_type == 'bfsi' %}
            <h2 class="text-2xl font-bold text-navy-950 font-outfit mb-4 border-l-4 border-navy-900 pl-3">Chapter 7: CAMELS Solvency Tracking Ledger</h2>
            <p class="text-slate-600 mb-6 text-sm leading-relaxed">
                The CAMELS Solvency framework evaluates Capital Adequacy (CAR Ratio vs RBI regulatory limits), Asset Quality (Gross and Net NPA trends), Management Efficiency (Cost-to-Income), Earnings (ROA/ROE), and Liquidity Funding stability (CASA %).
            </p>

            <div class="grid grid-cols-2 gap-8 mt-6">
                <!-- CAMELS scorecard -->
                <div class="border border-slate-200 rounded-lg p-6 bg-slate-50/50 flex flex-col justify-between">
                    <div>
                        <h3 class="font-bold text-navy-950 font-outfit text-sm uppercase tracking-wider border-b border-slate-200 pb-2 mb-4">CAMELS Scorecard</h3>
                        <ul class="space-y-3 text-sm">
                            <li class="flex justify-between"><span class="text-slate-500">Capital Adequacy (CAR):</span> <span class="font-bold text-slate-900">{{ "%.2f"|format(results.camels_ledger.capital_adequacy) }}% (RBI Min: 9-12%)</span></li>
                            <li class="flex justify-between border-t border-slate-100 pt-2"><span class="text-slate-500">Gross NPA %:</span> <span class="font-bold text-red-700">{{ "%.2f"|format(results.camels_ledger.gross_npa) }}%</span></li>
                            <li class="flex justify-between"><span class="text-slate-500">Net NPA %:</span> <span class="font-bold text-red-700">{{ "%.2f"|format(results.camels_ledger.net_npa) }}%</span></li>
                            <li class="flex justify-between border-t border-slate-100 pt-2"><span class="text-slate-500">Cost-to-Income Ratio:</span> <span class="font-semibold text-slate-950">{{ "%.2f"|format(results.camels_ledger.cost_income) }}%</span></li>
                            <li class="flex justify-between"><span class="text-slate-500">CASA Ratio:</span> <span class="font-bold text-green-700">{{ "%.2f"|format(results.camels_ledger.casa) }}%</span></li>
                            <li class="flex justify-between border-t border-slate-200 pt-2 text-navy-950"><span class="font-bold">Solvency status:</span> <span class="font-extrabold uppercase {% if results.altman_zone == 'Safe Zone' %} text-green-700 {% elif results.altman_zone == 'Grey Zone' %} text-amber-700 {% else %} text-red-700 {% endif %}">{{ results.altman_zone }}</span></li>
                        </ul>
                    </div>
                    <div class="mt-8 border-t border-slate-200 pt-4 text-xs text-slate-500 leading-relaxed">
                        * Solvency rating matches RBI guidelines for Capital Adequacy (CAR > 12.0%) and Net NPA limits.
                    </div>
                </div>
            {% else %}
            <h2 class="text-2xl font-bold text-navy-950 font-outfit mb-4 border-l-4 border-navy-900 pl-3">Chapter 7: Credit Risk Assessment & Altman's Z-Score</h2>
            <p class="text-slate-600 mb-6 text-sm leading-relaxed">
                Altman's Z-Score measures corporate solvency and bankruptcy risk based on balance sheet leverage and liquidity indices. Safe Zone (Z > 2.99) indicates low insolvency probability; Grey Zone (1.81 < Z < 2.99) indicates caution; Distress Zone (Z < 1.81) flags systemic concern.
            </p>

            <div class="grid grid-cols-2 gap-8 mt-6">
                <!-- Altman Z-Score -->
                <div class="border border-slate-200 rounded-lg p-6 bg-slate-50/50 flex flex-col justify-between">
                    <div>
                        <h3 class="font-bold text-navy-950 font-outfit text-sm uppercase tracking-wider border-b border-slate-200 pb-2 mb-4">Altman's Z-Score Solvency Tracking</h3>
                        <div class="flex items-center space-x-4 mt-4">
                            <span class="text-5xl font-extrabold font-outfit text-navy-950">{{ "%.2f"|format(results.altman_z_score) }}</span>
                            <div>
                                <span class="text-xs uppercase font-bold text-slate-400 tracking-wider">Solvency Status</span>
                                <p class="text-lg font-bold uppercase mt-0.5
                                    {% if results.altman_zone == 'Safe Zone' %} text-green-700
                                    {% elif results.altman_zone == 'Grey Zone' %} text-amber-700
                                    {% else %} text-red-700 {% endif %}">
                                    {{ results.altman_zone }}
                                </p>
                            </div>
                        </div>
                    </div>
                    <div class="mt-8 border-t border-slate-200 pt-4 text-xs text-slate-500 leading-relaxed">
                        * Safe Zone (Z > 2.99) indicates robust capitalization and solid operational cash flows.
                    </div>
                </div>
            {% endif %}

                <!-- VaR Metrics -->
                <div class="border border-slate-200 rounded-lg p-6 bg-slate-50/50 flex flex-col justify-between">
                    <div>
                        <h3 class="font-bold text-navy-950 font-outfit text-sm uppercase tracking-wider border-b border-slate-200 pb-2 mb-4">Historical Monte Carlo Value at Risk (10-Day VaR)</h3>
                        <div class="space-y-4 mt-4">
                            <div class="flex justify-between items-center">
                                <span class="text-sm text-slate-500 font-semibold">95% Confidence Level VaR:</span>
                                <span class="text-md font-bold text-navy-950">{{ "%.2f"|format(results.var_95) }}%</span>
                            </div>
                            <div class="flex justify-between items-center">
                                <span class="text-sm text-slate-500 font-semibold">99% Confidence Level VaR:</span>
                                <span class="text-md font-bold text-red-700">{{ "%.2f"|format(results.var_99) }}%</span>
                            </div>
                        </div>
                    </div>
                    <div class="mt-8 border-t border-slate-200 pt-4 text-xs text-slate-500 leading-relaxed">
                        Value at Risk represents the maximum simulated capital depreciation probability of the equity holding over a 10-day market horizon.
                    </div>
                </div>
            </div>
        </div>
        <div class="flex justify-between items-center border-t border-slate-100 pt-4 mt-8 text-xs text-slate-400 font-medium">
            <span>ValuationAI Credit Surveillance Report</span>
            <span>Page 7 of 8</span>
        </div>
    </div>

    <!-- CHAPTER 8: GEOPOLITICAL IMPACT ADDENDUM -->
    <div class="chapter-container bg-white shadow-xl max-w-5xl mx-auto my-8 border border-slate-100">
        <div>
            <div class="flex justify-between items-center border-b border-slate-200 pb-4 mb-6">
                <span class="text-sm font-bold text-navy-900 font-outfit uppercase tracking-wider">Chapter 8: Geopolitical Addendum</span>
                <span class="text-xs text-slate-400 font-medium">Symbol: {{ state.symbol }}</span>
            </div>

            <h2 class="text-2xl font-bold text-navy-950 font-outfit mb-4 border-l-4 border-navy-900 pl-3">Chapter 8: Geopolitical Event-Driven Impact Addendum</h2>
            <p class="text-slate-600 mb-6 text-sm leading-relaxed">
                Intern D's short-term dynamic overlays maps geopolitical, commodity, and systemic shocks directly onto the base valuation and risk models.
            </p>

            <div class="border border-slate-200 rounded-lg p-6 bg-slate-50/50 mt-6 space-y-4">
                <div class="flex justify-between border-b border-slate-200 pb-2">
                    <span class="text-sm font-semibold text-slate-500">Commodity / Brent Crude Shock Detected:</span>
                    <span class="text-sm font-bold {% if state.macro_stress_flag %} text-red-700 {% else %} text-green-700 {% endif %}">
                        {{ "YES" if state.macro_stress_flag else "NO" }}
                    </span>
                </div>
                <div class="flex justify-between border-b border-slate-200 pb-2">
                    <span class="text-sm font-semibold text-slate-500">Geopolitical WACC Risk Premium Overlay:</span>
                    <span class="text-sm font-bold text-navy-950">{{ "%.0f"|format(state.macro_overlay_shock_bps) }} bps</span>
                </div>
                <div class="mt-4">
                    <span class="text-xs uppercase font-bold text-slate-400 tracking-wider">Sentinel Analysis Commentary</span>
                    <p class="text-sm text-slate-600 mt-2 leading-relaxed">
                        {{ state.macro_analysis.reasoning or "No dynamic commodity risk overlays were activated during this underwriting cycle. Base discount rates remain anchored to long-term government bond yields." }}
                    </p>
                </div>
            </div>
            

            {% if state.optimisation_trace %}
            <div class="mt-8 border border-red-200 rounded-lg p-6 bg-red-50/40">
                <h3 class="font-bold text-red-800 font-outfit text-sm uppercase tracking-wider border-b border-red-200 pb-2 mb-4">Underwriting Optimization Diagnostic Trace</h3>
                <p class="text-xs text-red-700 leading-relaxed font-mono">
                    {{ state.optimisation_trace }}
                </p>
            </div>
            {% endif %}
        </div>
        <div class="flex justify-between items-center border-t border-slate-100 pt-4 mt-8 text-xs text-slate-400 font-medium">
            <span>ValuationAI Credit Surveillance Report</span>
            <span>Page 8 of 8</span>
        </div>
    </div>

</body>
</html>
"""

def sanitize_markdown_typography(text: str) -> str:
    if not isinstance(text, str):
        return text
    # Escape raw HTML characters to prevent XSS / HTML Injection in Playwright Chromium context
    text = html.escape(text)
    # Convert **bold** to <strong>bold</strong>
    text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', text)
    # Convert *italic* to <em>italic</em>
    text = re.sub(r'\*(.*?)\*', r'<em>\1</em>', text)
    # Strip stray unparsed markdown symbols (like `#, _, *, ~, ` ) that might bleed
    text = re.sub(r'[`#_~*]', '', text)
    return text

def sanitize_nested_data(data: Any) -> Any:
    if isinstance(data, dict):
        return {k: sanitize_nested_data(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [sanitize_nested_data(item) for item in data]
    elif isinstance(data, str):
        return sanitize_markdown_typography(data)
    else:
        return data

def ensure_playwright_browsers_installed():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            browser.close()
    except Exception as e:
        logger.warning("Playwright chromium launch failed or not installed. Attempting auto-installation: %s", e)
        try:
            import subprocess
            import sys
            # Attempt to install with system dependencies
            subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=True)
            logger.info("Playwright chromium browser and system dependencies installed successfully.")
        except Exception as install_err:
            logger.error("Failed to install Playwright chromium browser: %s", install_err)

def generate_pdf(state_data: Dict[str, Any], calc_results: Dict[str, Any], output_pdf_path: str):
    """Renders the Jinja2 HTML5 template with dynamic financial data and prints it via Playwright to PDF."""
    ensure_playwright_browsers_installed()
    logger.info("generate_pdf: Rendering Jinja2 template for symbol: %s", state_data.get('symbol'))
    
    # Run typography sanitization to fix markdown characters bleed in PDF output
    sanitized_state = sanitize_nested_data(state_data)
    sanitized_results = sanitize_nested_data(calc_results)
    
    # 1. Render HTML string with Jinja2
    template = Template(HTML_TEMPLATE)
    html_content = template.render(state=sanitized_state, results=sanitized_results)
    
    # 2. Compile via Playwright headless Chromium
    logger.info("generate_pdf: Launching Playwright headless Chromium...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        
        # Load HTML content
        page.set_content(html_content)
        
        # Wait for Tailwind CSS scripts to execute and style to settle
        page.wait_for_timeout(2000)
        
        # Print to PDF with print background and standard letter dimensions
        logger.info("generate_pdf: Compiling and saving print-ready PDF to: %s", output_pdf_path)
        page.pdf(
            path=output_pdf_path,
            format="A4",
            print_background=True,
            prefer_css_page_size=True,
            margin={"top": "0px", "bottom": "0px", "left": "0px", "right": "0px"}
        )
        browser.close()
        
    logger.info("generate_pdf: Print-ready credit dossier PDF compiled successfully at: %s", output_pdf_path)
    print(f"Successfully generated print-ready credit dossier PDF: {output_pdf_path}")
