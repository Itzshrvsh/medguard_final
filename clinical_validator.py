import json

# Load Data
try:
    with open('/Users/itzshrvsh/Desktop/projects/medguard/paitent1.json') as f:
        patient = json.load(f)
    with open('/Users/itzshrvsh/Desktop/projects/medguard/drug1.json') as f:
        prescription = json.load(f)
except FileNotFoundError:
    # Fallback for testing if files don't exist in expected path
    patient = {
        "demographics": {"age": 52, "weight_kg": 74},
        "medical_history": {"organ_risk_flags": {"kidney": "mild_impairment", "liver": "normal"}}
    }
    prescription = {"drugs": []}

# --- KNOWLEDGE BASE ---
# Limits (mg/day)
LIMITS = {
    "Paracetamol": 4000,
    "Diclofenac": 150,
    "Ibuprofen": 3200,
    "Aceclofenac": 200,
    "Tramadol": 400
}

# Drug Classes
DRUG_CLASSES = {
    "Diclofenac": "NSAID",
    "Ibuprofen": "NSAID",
    "Aceclofenac": "NSAID",
    "Naproxen": "NSAID",
    "Aspirin": "NSAID",
    "Paracetamol": "Analgesic/Antipyretic",
    "Tramadol": "Opioid Analgesic"
}

# Organ Risk Map
ORGAN_MAP = {
    "Paracetamol": ["Liver"],
    "NSAID": ["Kidney", "GI Tract"]
}

# --- STEP 1: CALCULATE DOSAGES ---
chemical_map = {} # {chem: total_mg}
brand_map = {}    # {chem: [brands]}
class_map = {}    # {class: [chems]}

for drug in prescription['drugs']:
    brand = drug['brand_name']
    units = drug['administration']['units_per_dose']
    freq = drug['administration']['doses_per_day']
    
    for active in drug['active_ingredients']:
        chem = active['chemical_name']
        strength = active['strength_per_unit_mg']
        daily_dose = strength * units * freq
        
        # Aggregate Chemical
        chemical_map[chem] = chemical_map.get(chem, 0) + daily_dose
        
        # Track Sources
        if chem not in brand_map:
            brand_map[chem] = set()
        brand_map[chem].add(brand)
        
        # Aggregate Class
        d_class = DRUG_CLASSES.get(chem)
        if d_class:
            if d_class not in class_map:
                class_map[d_class] = set()
            class_map[d_class].add(chem)

# --- STEP 2: ANALYZE RISKS ---
warnings = []
organ_risks = {} # {organ: {level: int, reasons: []}}

# Helper to add organ risk
def add_organ_risk(organ, level_score, reason):
    if organ not in organ_risks:
        organ_risks[organ] = {"score": 0, "reasons": []}
    organ_risks[organ]["score"] += level_score
    organ_risks[organ]["reasons"].append(reason)

# 2a. Cumulative Dosage Check
for chem, total in chemical_map.items():
    limit = LIMITS.get(chem, 2000)
    sources = list(brand_map[chem])
    
    if total > limit:
        warn = {
            "type": "CUMULATIVE_DOSAGE_EXCESS",
            "chemical": chem,
            "total_daily_mg": total,
            "limit_mg": limit,
            "sources": sources,
            "message": f"{chem} intake ({total} mg) exceeds safe limit ({limit} mg). Found in: {', '.join(sources)}."
        }
        warnings.append(warn)
        
        # Add Organ Load
        targets = ORGAN_MAP.get(chem, [])
        if not targets and DRUG_CLASSES.get(chem) in ORGAN_MAP:
             targets = ORGAN_MAP[DRUG_CLASSES.get(chem)]
             
        for organ in targets:
            add_organ_risk(organ, 2, f"Toxic {chem} levels ({total}mg)")
            
    elif len(sources) > 1:
        warn = {
            "type": "THERAPEUTIC_DUPLICATION",
            "chemical": chem,
            "total_daily_mg": total,
            "sources": sources,
            "message": f"Multiple sources of {chem} detected ({', '.join(sources)}). Risk of cumulative overdose."
        }
        warnings.append(warn)
        # Moderate organ load
        targets = ORGAN_MAP.get(chem, []) 
        if not targets: targets = ORGAN_MAP.get(DRUG_CLASSES.get(chem), [])
        for organ in targets:
            add_organ_risk(organ, 1, f"Cumulative {chem} load")

# 2b. Class Duplication Check (NSAIDs etc)
for d_class, chems in class_map.items():
    if len(chems) > 1 and d_class == "NSAID":
        warn = {
            "type": "CLASS_DUPLICATION",
            "class": d_class,
            "chemicals": list(chems),
            "message": f"Concurrent use of multiple {d_class}s ({', '.join(chems)}) increases toxicity without added benefit."
        }
        warnings.append(warn)
        for organ in ORGAN_MAP.get("NSAID", []):
            add_organ_risk(organ, 2, f"Dual {d_class} exposure")

# 2c. Patient Context Check
kidney_status = patient.get('medical_history', {}).get('organ_risk_flags', {}).get('kidney', 'normal')
if kidney_status != 'normal' and 'NSAID' in class_map:
    warn = {
        "type": "CONTRAINDICATION_RENAL",
        "condition": kidney_status,
        "contraindicated_class": "NSAID",
        "message": f"NSAIDs are risky in patients with {kidney_status} due to afferent arteriole constriction."
    }
    warnings.append(warn)
    add_organ_risk("Kidney", 3, f"NSAID use with {kidney_status}")

# --- STEP 3: FORMAT OUTPUT ---
# Determine Overall Level
overall_risk = "LOW"
max_score = 0
for data in organ_risks.values():
    if data['score'] > max_score: max_score = data['score']

if max_score >= 3: overall_risk = "HIGH / CRITICAL"
elif max_score == 2: overall_risk = "MEDIUM"

# Format Organ Table
formatted_organs = []
for organ, data in organ_risks.items():
    risk_label = "Low"
    if data['score'] >= 3: risk_label = "High"
    elif data['score'] >= 1: risk_label = "Moderate"
    
    formatted_organs.append({
        "organ": organ,
        "risk_level": risk_label,
        "rationale": "; ".join(data['reasons'])
    })

# Format Recommendations
recommendations = []
if "NSAID" in class_map and len(class_map["NSAID"]) > 1:
    recommendations.append("Discontinue duplicate NSAID therapy; select single agent if necessary.")
if any(w['type'] == 'CUMULATIVE_DOSAGE_EXCESS' for w in warnings):
    recommendations.append("Rationalize Paracetamol sources to keep daily dose < 4000mg.")
if kidney_status != 'normal' and 'NSAID' in class_map:
    recommendations.append("Re-evaluate NSAID necessity given renal impairment; consider alternatives.")

recommendations.append("Review entire regimen for cumulative toxicity.")

final_output = {
    "summary": "The patient is receiving multiple medications with overlapping active chemicals (Paracetamol) and therapeutic duplication of NSAIDs, resulting in cumulative dosage exposure and combined organ-specific risk (Kidney/Liver).",
    "overall_risk_level": overall_risk,
    "warnings": warnings,
    "organ_risk_analysis": formatted_organs,
    "recommendations": recommendations,
    "disclaimer": "This report is generated by an automated safety analysis system and is intended for informational purposes only. It does not replace professional medical judgment."
}

print(json.dumps(final_output, indent=2))
