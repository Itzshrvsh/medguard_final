import sys
import os
import json

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from llm_service import calculate_cumulative_dosages, analyze_clinical_risks, get_dosage_context

def test_drug1():
    print("--- Testing Drug 1 (Critical Safety) ---")
    with open('drug1.json') as f:
        meds = json.load(f).get('drugs', [])
    with open('paitent1.json') as f:
        patient = json.load(f)
        
    dosages = calculate_cumulative_dosages(meds)
    print(f"Dosages: {dosages}")
    
    risks = analyze_clinical_risks(patient, dosages)
    print(f"Risk Level: {risks['risk_level']}")
    print(f"Warnings: {risks['warnings']}")
    
    # Assertions for Drug 1
    assert risks['risk_level'] == 'High', "Drug1 should be High Risk"
    
    # Check Warnings Structure
    warnings = risks.get('warnings', {})
    assert 'therapeutic_duplication' in warnings, "Should have therapeutic_duplication section"
    assert any("Paracetamol" in w for w in warnings['therapeutic_duplication']), "Should detect Paracetamol dup/overdose"
    assert any("Duplicate NSAID" in w for w in warnings['therapeutic_duplication']), "Should detect NSAID stacking"
    
def test_drug2():
    print("\n--- Testing Drug 2 (Nuanced Safety) ---")
    with open('drug2.json') as f:
        data = json.load(f)
        meds = data.get('drugs', [])
            
    with open('paitent1.json') as f:
        patient = json.load(f)
        
    dosages = calculate_cumulative_dosages(meds)
    context = get_dosage_context(dosages)
    print(f"Dosages: {dosages}")
    print(f"Context: {context}")
    
    risks = analyze_clinical_risks(patient, dosages)
    print(f"Risk Level: {risks['risk_level']}")
    print(f"Justification: {risks['justification']}")
    
    # Assertions for Drug 2
    assert risks['risk_level'] == 'High', "Drug2 should be High Risk (Renal)"
    assert "NSAID use in Renal Impairment" in risks['justification'], "Justification should mention NSAID/Renal"
    assert "SAFE" in context['paracetamol'] or "Safe" in context['paracetamol'], "Paracetamol should be marked safe"

if __name__ == "__main__":
    try:
        test_drug1()
        test_drug2()
        print("\n✅ ALL TESTS PASSED")
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        sys.exit(1)
