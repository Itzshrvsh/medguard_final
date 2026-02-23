import json

# Load Data
try:
    with open('/Users/itzshrvsh/Desktop/projects/medguard/paitent1.json') as f:
        patient = json.load(f)
    with open('/Users/itzshrvsh/Desktop/projects/medguard/drug1.json') as f:
        prescription = json.load(f)
except Exception as e:
    print(f"Data Load Error: {e}")
    exit()

# --- KNOWLEDGE BASE ---
LIMITS = {
    "Paracetamol": 4000,
    "Diclofenac": 150,
    "Ibuprofen": 3200,
    "Aceclofenac": 200,
    "Tramadol": 400
}

DRUG_CLASSES = {
    "Diclofenac": "NSAID",
    "Ibuprofen": "NSAID",
    "Aceclofenac": "NSAID", 
    "Paracetamol": "Analgesic",
    "Tramadol": "Opioid"
}

ORGAN_IMPACT = {
    "Paracetamol": "Liver",
    "NSAID": "Kidney/GI"
}

# --- AUDIT LOGIC ---
errors = []        # Issues in the prescription/regimen
corrections = []   # How to fix the clinical logic/regimen
focus_points = []  # What the output should prioritize

# 1. Calculate Cumulative Doses
chem_totals = {}
chem_sources = {}
class_totals = {}

for drug in prescription['drugs']:
    for active in drug['active_ingredients']:
        chem = active['chemical_name']
        strength = active['strength_per_unit_mg']
        freq = drug['administration']['doses_per_day']
        units = drug['administration']['units_per_dose']
        
        daily = strength * units * freq
        
        chem_totals[chem] = chem_totals.get(chem, 0) + daily
        
        if chem not in chem_sources: chem_sources[chem] = []
        chem_sources[chem].append(drug['brand_name'])
        
        d_class = DRUG_CLASSES.get(chem)
        if d_class:
            if d_class not in class_totals: class_totals[d_class] = []
            class_totals[d_class].append(chem)

# 2. Analyze & Generate Critique

# A. Paracetamol Overdose
pcm_dose = chem_totals.get("Paracetamol", 0)
if pcm_dose > LIMITS["Paracetamol"]:
    errors.append(f"Paracetamol daily dose ({pcm_dose} mg) exceeds limit (4000 mg).")
    corrections.append(f"Logic: Paracetamol from {', '.join(chem_sources['Paracetamol'])} must be summed. {pcm_dose}mg > 4000mg = Hepatotoxicity Risk.")
    focus_points.append("Immediate reduction of Paracetamol total daily dose.")

# B. Class Duplication (NSAIDs)
nsaids = class_totals.get("NSAID", [])
if len(set(nsaids)) > 1:
    errors.append(f"Therapeutic Duplication: Multiple NSAIDs prescribed ({', '.join(set(nsaids))}).")
    corrections.append("Logic: Combining NSAIDs increases renal/GI toxicity without better efficacy. Treat as class-level duplication.")
    focus_points.append("Discontinuation of duplicate NSAID therapy.")

# C. Renal Contraindication
kidney = patient.get('medical_history', {}).get('organ_risk_flags', {}).get('kidney', 'normal')
if kidney != 'normal' and nsaids:
    errors.append(f"Unsafe Drug-Disease Pair: NSAIDs prescribed to patient with {kidney}.")
    corrections.append("Logic: NSAIDs constrict afferent arterioles; unsafe in pre-existing renal impairment.")
    focus_points.append("Avoidance of NSAIDs in renal patient.")

# --- OUTPUT FORMATTER ---
print("### Identified Errors")
if not errors: print("None.")
for e in errors: print(f"- {e}")

print("\n### Why Each Is Incorrect")
# Here we explain *why* the regimen is flawed based on pharmacology
if pcm_dose > LIMITS["Paracetamol"]:
    print(f"- Paracetamol safety is determined by TOTAL daily liver load, not individual pill strength. {pcm_dose}mg saturates glutathione pathways.")
if len(set(nsaids)) > 1:
    print("- NSAIDs share the same COX-inhibition mechanism. Stacking them multiplies adverse event risk (bleeding/renal failure) exponentially, not additively.")
if kidney != 'normal' and nsaids:
    print(f"- {kidney} implies reduced renal reserve. NSAIDs remove the prostaglandin-mediated vasodilation required to maintain GFR in this state.")

print("\n### How to Correct the Logic")
for c in corrections: print(f"- {c}")

print("\n### What the Correct Output Should Focus On")
for f in focus_points: print(f"- {f}")
print("- Chemical-level aggregation (Sources -> Total Mg).")
print("- Organ-specific risk (Liver: Paracetamol, Kidney: NSAIDs).")
print("- Deprescribing recommendations (review-oriented).")
