"""
Dosage Ranges Database
Typical and maximum therapeutic dosages for common drugs.
Prevents implausible dosage calculations (e.g., 3300mg diclofenac).
"""

from typing import Dict, Tuple, Optional

# Drug name (lowercase) -> (min_mg/day, typical_max_mg/day, absolute_max_mg/day)
# Values represent TOTAL DAILY DOSE
DOSAGE_RANGES: Dict[str, Tuple[float, float, float]] = {
    # NSAIDs
    "ibuprofen": (200, 2400, 3200),  # Typical max 2400, absolute max 3200
    "diclofenac": (50, 150, 200),
    "naproxen": (250, 1000, 1500),
    "celecoxib": (100, 400, 800),
    "indomethacin": (25, 150, 200),
    "ketorolac": (10, 40, 40),  # Very short-term use
    "etoricoxib": (30, 120, 120),
    "mefenamic acid": (500, 1500, 1500),
    
    # Analgesics
    "paracetamol": (500, 3000, 4000),  # Preferred max 3000, absolute max 4000
    "acetaminophen": (500, 3000, 4000),
    "tramadol": (50, 400, 400),
    "codeine": (15, 240, 360),
    
    # Antidepressants - SSRIs
    "fluoxetine": (10, 80, 80),
    "sertraline": (25, 200, 200),
    "escitalopram": (5, 20, 20),
    "citalopram": (10, 40, 40),
    "paroxetine": (10, 50, 60),
    
    # Antidepressants - SNRIs
    "duloxetine": (30, 120, 120),
    "venlafaxine": (37.5, 225, 375),
    
    # Antidepressants - Tricyclics
    "amitriptyline": (10, 150, 300),
    "nortriptyline": (25, 150, 150),
    
    # Antihypertensives - ACE Inhibitors
    "enalapril": (2.5, 40, 40),
    "lisinopril": (2.5, 40, 80),
    "ramipril": (1.25, 10, 20),
    
    # Antihypertensives - ARBs
    "losartan": (25, 100, 100),
    "valsartan": (40, 320, 320),
    "telmisartan": (20, 80, 80),
    
    # Antihypertensives - Beta Blockers
    "metoprolol": (25, 400, 400),
    "atenolol": (25, 100, 200),
    "bisoprolol": (2.5, 10, 20),
    "carvedilol": (3.125, 50, 100),
    "propranolol": (40, 320, 640),
    
    # Antihypertensives - Calcium Channel Blockers
    "amlodipine": (2.5, 10, 10),
    "nifedipine": (10, 120, 180),
    "diltiazem": (120, 360, 540),
    
    # Antihypertensives - Diuretics
    "furosemide": (20, 600, 600),
    "hydrochlorothiazide": (12.5, 50, 100),
    "spironolactone": (25, 100, 400),
    
    # Antidiabetics
    "metformin": (500, 2550, 3000),
    "glipizide": (2.5, 40, 40),
    "sitagliptin": (25, 100, 100),
    "empagliflozin": (10, 25, 25),
    
    # Anticoagulants
    "warfarin": (1, 10, 20),  # Highly variable, INR-dependent
    "rivaroxaban": (10, 20, 20),
    "apixaban": (2.5, 10, 10),
    
    # PPIs
    "omeprazole": (10, 40, 120),
    "pantoprazole": (20, 80, 80),
    "lansoprazole": (15, 60, 60),
    "esomeprazole": (20, 40, 40),
    
    # Statins
    "atorvastatin": (10, 80, 80),
    "simvastatin": (5, 40, 80),
    "rosuvastatin": (5, 40, 40),
    
    # Corticosteroids
    "prednisone": (2.5, 60, 100),
    "prednisolone": (2.5, 60, 100),
    "dexamethasone": (0.5, 16, 20),
}


def get_dosage_range(drug_name: str) -> Optional[Tuple[float, float, float]]:
    """
    Returns (min, typical_max, absolute_max) daily dosage in mg.
    
    Args:
        drug_name: Drug name (case-insensitive)
    
    Returns:
        Tuple of (min, typical_max, absolute_max) or None if not found
    """
    return DOSAGE_RANGES.get(drug_name.lower().strip())


def validate_dosage(drug_name: str, daily_mg: float) -> Dict[str, any]:
    """
    Validates that a dosage is plausible.
    
    Args:
        drug_name: Drug name
        daily_mg: Total daily dose in mg
    
    Returns:
        {
            "is_plausible": bool,
            "severity": "safe" | "high_dose" | "overdose" | "extreme",
            "expected_range": tuple or None,
            "message": str
        }
    """
    dosage_range = get_dosage_range(drug_name)
    
    if dosage_range is None:
        return {
            "is_plausible": None,
            "severity": "unknown",
            "expected_range": None,
            "message": f"No dosage data for '{drug_name}'"
        }
    
    min_dose, typical_max, absolute_max = dosage_range
    
    # Categorize dosage
    if daily_mg < min_dose * 0.5:
        return {
            "is_plausible": True,
            "severity": "subtherapeutic",
            "expected_range": dosage_range,
            "message": f"{drug_name}: {daily_mg}mg/day is below typical therapeutic range ({min_dose}-{typical_max}mg)"
        }
    elif daily_mg <= typical_max:
        return {
            "is_plausible": True,
            "severity": "safe",
            "expected_range": dosage_range,
            "message": f"{drug_name}: {daily_mg}mg/day is within normal range"
        }
    elif daily_mg <= absolute_max:
        return {
            "is_plausible": True,
            "severity": "high_dose",
            "expected_range": dosage_range,
            "message": f"{drug_name}: {daily_mg}mg/day exceeds typical max ({typical_max}mg) but within absolute max ({absolute_max}mg)"
        }
    elif daily_mg <= absolute_max * 2:
        return {
            "is_plausible": False,
            "severity": "overdose",
            "expected_range": dosage_range,
            "message": f"{drug_name}: {daily_mg}mg/day exceeds maximum safe dose ({absolute_max}mg)"
        }
    else:
        return {
            "is_plausible": False,
            "severity": "extreme",
            "expected_range": dosage_range,
            "message": f"{drug_name}: {daily_mg}mg/day is EXTREME OVERDOSE (>2x max of {absolute_max}mg). Likely calculation error."
        }


def format_dosage_range(drug_name: str) -> str:
    """
    Returns a human-readable dosage range string.
    
    Example: "ibuprofen: 200-2400mg/day (max 3200mg)"
    """
    dosage_range = get_dosage_range(drug_name)
    if dosage_range is None:
        return f"{drug_name}: Range unknown"
    
    min_dose, typical_max, absolute_max = dosage_range
    return f"{drug_name}: {min_dose}-{typical_max}mg/day (absolute max {absolute_max}mg)"
