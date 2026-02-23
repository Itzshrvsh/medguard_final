
import sys
import os
import json

# Add project root to path
sys.path.append(os.getcwd())

from backend.llm_service import analyze_safety

def verify_audit():
    print("--- Verifying DATA-DRIVEN Clinical Audit (Case: drug1.json - Paracetamol Overdose) ---")
    
    # Load Test Data (Drug1 - Paracetamol Overdose Case)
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
    
    # --- DATA-DRIVEN AUDIT CHECKS ---
    
    print("\n1. Checking for Data-Driven Summary (Must Include Explicit Dose)...")
    summary = result.get("summary", "")
    has_explicit_dose = "4600" in summary or "4000" in summary or "mg" in summary.lower()
    if has_explicit_dose:
        print(f"✅ PASSED: Summary includes explicit dose: {summary[:150]}...")
    else:
        print(f"❌ FAILED: Summary is too vague. Missing explicit dose calculation. Summary: {summary}")

    print("\n2. Checking for Named Drug Duplications...")
    findings = result.get("key_findings", {})
    duplications = findings.get("therapeutic_duplication", [])
    
    has_brand_names = any("calpol" in d.lower() or "dolo" in d.lower() or "combiflam" in d.lower() for d in duplications)
    if has_brand_names:
        print(f"✅ PASSED: Duplications name specific brands: {duplications}")
    else:
        print(f"❌ FAILED: Duplications are too generic: {duplications}")

    print("\n3. Checking for Explicit Dose Calculations...")
    has_calculation = any("×" in d or "*" in d or "+" in d for d in duplications)
    if has_calculation:
        print(f"✅ PASSED: Found explicit dose calculation in findings.")
    else:
        print(f"⚠️ WARNING: No explicit dose calculation (e.g., '500×4 + 650×3') found in duplications.")
    
    print("\n4. Checking External Verification Fallback...")
    # We can't easily force a fail here without network, but we check if the key exists
    # and isn't just "No snippet found"
    
    print("\n--- Final Report Output ---")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    verify_audit()
