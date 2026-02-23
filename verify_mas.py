
import sys
import os
import json

# Add backend to path
sys.path.append(os.path.join(os.getcwd()))

from backend.main_agent import AgentOrchestrator

def test_mas_flow():
    print("--- Testing Multi-Agent System (MAS) Flow ---")
    
    # Load Test Data
    try:
        with open('drug1.json') as f:
            med_data = json.load(f).get('drugs', [])
        with open('paitent1.json') as f:
            patient_data = json.load(f)
    except FileNotFoundError:
        print("Error: Test files (drug1.json/paitent1.json) not found.")
        return

    # Run Orchestrator
    orchestrator = AgentOrchestrator()
    report = orchestrator.run_analysis(patient_data, med_data)
    
    # Output Results
    print(json.dumps(report, indent=2))
    
    # Assertions
    # 1. Check Dosage Agent
    dosage_analysis = report['clinical_analysis']['dosages']['dosage_analysis']
    para_check = next((d for d in dosage_analysis if 'paracetamol' in d['ingredient']), None)
    assert para_check, "Paracetamol should be analyzed"
    assert "CRITICAL" in para_check['assessment'] or "Overdose" in para_check['assessment'], "Paracetamol should be critical overdose"
    
    # 2. Check Interaction Agent
    # Note: Interaction depends on LLM, so we check structure primarily
    interactions = report['clinical_analysis']['interactions']
    assert 'interactions' in interactions, "Interaction Agent should return 'interactions' key"
    
    # 3. Check Simulation Agent
    sim_summary = report['clinical_analysis']['simulation'].get('simulation_summary')
    assert sim_summary, "Simulation Agent should return a summary"
    
    print("\n✅ MAS VERIFICATION PASSED")

if __name__ == "__main__":
    test_mas_flow()
