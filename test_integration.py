
import sys
import os
import json

# Add project root to path
sys.path.append(os.getcwd())

from backend.llm_service import analyze_safety

def test_integration():
    print("--- Testing LLM Service Integration (Legacy Mapping) ---")
    
    # Load Test Data
    try:
        with open('drug1.json') as f:
            med_data = json.load(f).get('drugs', [])
        with open('paitent1.json') as f:
            patient_data = json.load(f)
    except FileNotFoundError:
        print("Error: Test files not found.")
        return

    # Run Analysis
    result = analyze_safety(patient_data, med_data)
    
    # Output
    print(json.dumps(result, indent=2))
    
    # Assertions
    assert "summary" in result
    assert "risk_level" in result
    assert "interaction_warnings" in result
    assert "dosage_warnings" in result
    assert "recommendations" in result
    
    # Check for specific findings from MAS
    assert any("CRITICAL" in w for w in result["dosage_warnings"]), "Paracetamol critical warning missing in mapped output"
    
    print("\n✅ INTEGRATION VERIFICATION PASSED")

if __name__ == "__main__":
    test_integration()
