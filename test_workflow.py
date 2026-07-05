import os
import asyncio
import time
import pytest
from google.adk.sessions import InMemorySessionService
from google.adk import Runner
from google.adk.apps import App
from google.genai import types

import agent_workflow
import report_generator

@pytest.fixture(scope="module")
def workflow_runner():
    agent_workflow.patch_gemini_if_needed()
    wf = agent_workflow.root_agent
    app = App(name="ValuationAI_Test", root_agent=wf)
    session_service = InMemorySessionService()
    runner = Runner(app=app, session_service=session_service, auto_create_session=True)
    return runner, session_service

def test_company_appraisal(workflow_runner, symbol, expected_sector, expected_years):
    runner, session_service = workflow_runner
    msg = types.Content(parts=[types.Part.from_text(text="run")])
    state_delta = {
        "symbol": symbol,
        "session_id": "",
        "g_sec_yield": 0.0712,
        "erp": 0.055
    }
    
    session_id = f"test_{symbol.lower()}"
    events = list(runner.run(user_id="tester", session_id=session_id, new_message=msg, state_delta=state_delta))
    
    session = asyncio.run(session_service.get_session(app_name="ValuationAI_Test", user_id="tester", session_id=session_id))
    state = session.state
    results = state['calculation_results']
    
    assert state['sector_type'] == expected_sector, f"{symbol} should be routed to {expected_sector}."
    assert len(results['explicit_forecast_flows']) == expected_years, f"{symbol} must have {expected_years}-year forecast horizon."
    assert results['intrinsic_value'] > 0, f"{symbol} intrinsic value should be positive."
    
    if expected_sector == "bfsi":
        assert results['camels_ledger']['capital_adequacy'] > 0, "CAR ratio should be calculated."
        assert results['camels_ledger']['casa'] > 0, "CASA ratio should be calculated."
        assert results['camels_ledger']['gross_npa'] > 0, "Gross NPA should be calculated."
    elif expected_sector == "tech_services":
        assert results['sga_expense'] > 0, "SG&A should be tracked."
    elif expected_sector == "pharma_life":
        assert results['rd_expense'] > 0, "R&D should be tracked."
        assert results['rd_asset_base'] > 0, "R&D asset base should be capitalized."

    # Generate and verify PDF report
    pdf_path = f"{symbol}_credit_dossier.pdf"
    if os.path.exists(pdf_path):
        try:
            os.remove(pdf_path)
        except:
            pass
    report_generator.generate_pdf(state, results, pdf_path)
    assert os.path.exists(pdf_path), f"{symbol} PDF report file was not created."

def test_cache_hit_validation(workflow_runner):
    runner, session_service = workflow_runner
    msg = types.Content(parts=[types.Part.from_text(text="run")])
    
    # Run once to cache
    state_delta_1 = {
        "symbol": "INFY",
        "session_id": "",
        "g_sec_yield": 0.0712,
        "erp": 0.055
    }
    events_1 = list(runner.run(user_id="tester", session_id="test_infy_1", new_message=msg, state_delta=state_delta_1))
    
    session_1 = asyncio.run(session_service.get_session(app_name="ValuationAI_Test", user_id="tester", session_id="test_infy_1"))
    val_1 = session_1.state['calculation_results']['intrinsic_value']
    
    # Run second time - should hit cache
    start_time = time.time()
    events_2 = list(runner.run(user_id="tester", session_id="test_infy_2", new_message=msg, state_delta=state_delta_1))
    elapsed_time = time.time() - start_time
    
    session_2 = asyncio.run(session_service.get_session(app_name="ValuationAI_Test", user_id="tester", session_id="test_infy_2"))
    val_2 = session_2.state['calculation_results']['intrinsic_value']
    
    assert val_1 == val_2, f"Cached intrinsic value should match previous calculation: val_1={val_1}, val_2={val_2}"
    
    # Inspect events to verify that only supervisor and calculator nodes executed
    nodes_executed = []
    for ev in events_2:
        if ev.node_info and ev.node_info.path:
            nodes_executed.append(ev.node_info.path)
            
    executed_nodes_str = str(nodes_executed).lower()
    assert "harvester" not in executed_nodes_str, "Harvester node should have been skipped."
    assert "narrative" not in executed_nodes_str, "Narrative node should have been skipped."
    assert "macro" not in executed_nodes_str, "Macro node should have been skipped."

if __name__ == "__main__":
    import sys
    sys.exit(pytest.main(["test_workflow.py", "-v"]))
