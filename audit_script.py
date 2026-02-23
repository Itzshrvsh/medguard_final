import json

# Load Data
with open('/Users/itzshrvsh/Desktop/projects/medguard/paitent1.json') as f:
    patient = json.load(f)

with open('/Users/itzshrvsh/Desktop/projects/medguard/drug1.json') as f:
    prescription = json.load(f)

# Step 1: Recalculate Daily Doses
chemical_map = {} # {chem_name: total_mg}
brand_map = {} # {chem_name: [brands]}

for drug in prescription['drugs']:
    brand = drug['brand_name']
    units = drug['administration']['units_per_dose']
    freq = drug['administration']['doses_per_day']
    
    for active in drug['active_ingredients']:
        chem = active['chemical_name']
        strength = active['strength_per_unit_mg']
        
        daily_dose = strength * units * freq
        
        chemical_map[chem] = chemical_map.get(chem, 0) + daily_dose
        
        if chem not in brand_map:
            brand_map[chem] = set()
        brand_map[chem].add(brand)

# Step 2: Validate Limits & Risks
# Limits (Adult Standard)
limits = {
    "Paracetamol": 4000,
    "Diclofenac": 150,
    "Ibuprofen": 3200, # Rx limit, OTC is 1200
    "Aceclofenac": 200,
    "Tramadol": 400
}

# Organ Map
organ_risk = {
    "Paracetamol": "Liver",
    "Diclofenac": "Kidney/Stomach",
    "Ibuprofen": "Kidney/Stomach",
    "Aceclofenac": "Kidney/Stomach"
}

print("--- ANALYSIS REPORT ---")

# Check for Exceedance
for chem, total in chemical_map.items():
    limit = limits.get(chem, 2000) # Default conservative
    sources = list(brand_map[chem])
    
    print(f"CHEMICAL: {chem}")
    print(f"TOTAL DOSE: {total} mg")
    print(f"SOURCES: {', '.join(sources)}")
    print(f"LIMIT: {limit} mg")
    
    if total > limit:
        print(f"STATUS: EXCEEDED (By {total - limit} mg)")
    else:
        print(f"STATUS: SAFE")
    print("-" * 20)

# Check for Class Duplication (NSAIDs)
nsaids = ["Diclofenac", "Ibuprofen", "Aceclofenac", "Naproxen", "Aspirin"]
present_nsaids = [c for c in chemical_map.keys() if c in nsaids]
if len(present_nsaids) > 1:
    print(f"RISK: MULTI-DRUG SAME-CLASS DETECTED (NSAIDs)")
    print(f"Chemicals: {', '.join(present_nsaids)}")
    print("Mechanism: Additive nephrotoxicity and GI bleeding risk without increased efficacy.")

# Check Patient Specific Qualifiers
kidney_status = patient['medical_history']['organ_risk_flags']['kidney']
if kidney_status != "normal" and len(present_nsaids) > 0:
    print(f"RISK: NEPHROTOXIC DRUG IN RENAL PATIENT")
    print(f"Condition: {kidney_status}")
    print(f"Drugs: {', '.join(present_nsaids)}")
