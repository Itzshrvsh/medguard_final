"""
Drug Classification Database
Curated list of common drugs with their pharmacological classes.
Prevents misclassification errors (e.g., Duloxetine as NSAID).
"""

from typing import Dict, Optional

# Drug name (lowercase) -> Primary pharmacological class
DRUG_CLASSES: Dict[str, str] = {
    # NSAIDs (Non-Steroidal Anti-Inflammatory Drugs)
    "ibuprofen": "NSAID",
    "diclofenac": "NSAID",
    "naproxen": "NSAID",
    "celecoxib": "NSAID",
    "indomethacin": "NSAID",
    "ketorolac": "NSAID",
    "etoricoxib": "NSAID",
    "piroxicam": "NSAID",
    "mefenamic acid": "NSAID",
    "aspirin": "NSAID",  # Also antiplatelet, but NSAID for safety purposes
    
    # Analgesics (Non-NSAID)
    "paracetamol": "Analgesic/Antipyretic",
    "acetaminophen": "Analgesic/Antipyretic",
    "tramadol": "Opioid Analgesic",
    "morphine": "Opioid Analgesic",
    "codeine": "Opioid Analgesic",
    "fentanyl": "Opioid Analgesic",
    "oxycodone": "Opioid Analgesic",
    
    # Antidepressants - SSRIs
    "fluoxetine": "SSRI Antidepressant",
    "sertraline": "SSRI Antidepressant",
    "escitalopram": "SSRI Antidepressant",
    "citalopram": "SSRI Antidepressant",
    "paroxetine": "SSRI Antidepressant",
    
    # Antidepressants - SNRIs
    "duloxetine": "SNRI Antidepressant",
    "venlafaxine": "SNRI Antidepressant",
    "desvenlafaxine": "SNRI Antidepressant",
    
    # Antidepressants - Other
    "amitriptyline": "Tricyclic Antidepressant",
    "nortriptyline": "Tricyclic Antidepressant",
    "bupropion": "Atypical Antidepressant",
    "mirtazapine": "Atypical Antidepressant",
    
    # Antihypertensives - ACE Inhibitors
    "enalapril": "ACE Inhibitor",
    "lisinopril": "ACE Inhibitor",
    "ramipril": "ACE Inhibitor",
    "perindopril": "ACE Inhibitor",
    
    # Antihypertensives - ARBs
    "losartan": "ARB",
    "valsartan": "ARB",
    "telmisartan": "ARB",
    "irbesartan": "ARB",
    
    # Antihypertensives - Beta Blockers
    "metoprolol": "Beta Blocker",
    "atenolol": "Beta Blocker",
    "bisoprolol": "Beta Blocker",
    "carvedilol": "Beta Blocker",
    "propranolol": "Beta Blocker",
    
    # Antihypertensives - Calcium Channel Blockers
    "amlodipine": "Calcium Channel Blocker",
    "nifedipine": "Calcium Channel Blocker",
    "diltiazem": "Calcium Channel Blocker",
    "verapamil": "Calcium Channel Blocker",
    
    # Antihypertensives - Diuretics
    "furosemide": "Loop Diuretic",
    "hydrochlorothiazide": "Thiazide Diuretic",
    "spironolactone": "Potassium-Sparing Diuretic",
    "chlorthalidone": "Thiazide-Like Diuretic",
    
    # Antidiabetics
    "metformin": "Biguanide",
    "glipizide": "Sulfonylurea",
    "glyburide": "Sulfonylurea",
    "sitagliptin": "DPP-4 Inhibitor",
    "empagliflozin": "SGLT2 Inhibitor",
    "insulin": "Insulin",
    
    # Anticoagulants/Antiplatelets
    "warfarin": "Anticoagulant",
    "rivaroxaban": "Anticoagulant",
    "apixaban": "Anticoagulant",
    "clopidogrel": "Antiplatelet",
    
    # PPIs (Proton Pump Inhibitors)
    "omeprazole": "Proton Pump Inhibitor",
    "pantoprazole": "Proton Pump Inhibitor",
    "lansoprazole": "Proton Pump Inhibitor",
    "esomeprazole": "Proton Pump Inhibitor",
    
    # H2 Blockers
    "ranitidine": "H2 Receptor Antagonist",
    "famotidine": "H2 Receptor Antagonist",
    
    # Statins
    "atorvastatin": "Statin",
    "simvastatin": "Statin",
    "rosuvastatin": "Statin",
    "pravastatin": "Statin",
    
    # Antibiotics
    "amoxicillin": "Penicillin Antibiotic",
    "azithromycin": "Macrolide Antibiotic",
    "ciprofloxacin": "Fluoroquinolone Antibiotic",
    "doxycycline": "Tetracycline Antibiotic",
    
    # Corticosteroids
    "prednisone": "Corticosteroid",
    "prednisolone": "Corticosteroid",
    "dexamethasone": "Corticosteroid",
    "hydrocortisone": "Corticosteroid",
    
    # Antihistamines
    "cetirizine": "Antihistamine",
    "loratadine": "Antihistamine",
    "diphenhydramine": "Antihistamine",
    
    # Benzodiazepines
    "diazepam": "Benzodiazepine",
    "alprazolam": "Benzodiazepine",
    "lorazepam": "Benzodiazepine",
}


def get_drug_class(drug_name: str) -> Optional[str]:
    """
    Returns the pharmacological class for a given drug.
    
    Args:
        drug_name: Drug name (case-insensitive)
    
    Returns:
        Drug class string, or None if not found
    """
    return DRUG_CLASSES.get(drug_name.lower().strip())


def validate_drug_class_claim(drug_name: str, claimed_class: str) -> Dict[str, any]:
    """
    Validates that a drug is correctly classified.
    
    Args:
        drug_name: Drug name
        claimed_class: The class the report claims this drug belongs to
    
    Returns:
        {
            "is_valid": bool,
            "actual_class": str or None,
            "error_message": str or None
        }
    """
    actual_class = get_drug_class(drug_name)
    
    if actual_class is None:
        return {
            "is_valid": None,  # Unknown drug
            "actual_class": None,
            "error_message": f"Drug '{drug_name}' not in classification database"
        }
    
    # Normalize for comparison (case-insensitive, basic matching)
    claimed_normalized = claimed_class.lower().strip()
    actual_normalized = actual_class.lower().strip()
    
    # Check if claimed class is substring of actual or vice versa
    # (e.g., "NSAID" matches "NSAID" or "Non-Steroidal Anti-Inflammatory")
    is_match = (
        claimed_normalized in actual_normalized or
        actual_normalized in claimed_normalized
    )
    
    if is_match:
        return {
            "is_valid": True,
            "actual_class": actual_class,
            "error_message": None
        }
    else:
        return {
            "is_valid": False,
            "actual_class": actual_class,
            "error_message": f"Misclassification: '{drug_name}' is {actual_class}, not {claimed_class}"
        }


def get_therapeutic_duplicates(drug_list: list[str]) -> Dict[str, list[str]]:
    """
    Identifies drugs in the same therapeutic class (potential duplicates).
    
    Args:
        drug_list: List of drug names
    
    Returns:
        Dict mapping class -> list of drugs in that class
    """
    from collections import defaultdict
    
    duplicates = defaultdict(list)
    
    for drug in drug_list:
        drug_class = get_drug_class(drug)
        if drug_class:
            duplicates[drug_class].append(drug)
    
    # Filter to only classes with 2+ drugs
    return {k: v for k, v in duplicates.items() if len(v) >= 2}
