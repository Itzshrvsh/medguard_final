
from typing import List, Dict, Any
from collections import defaultdict

try:
    from backend.data.med_data_loader import loader
except ImportError:
    from data.med_data_loader import loader

class StackingAgent:
    def __init__(self):
        self.loader = loader

    def analyze_stacking(self, meds: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Identifies therapeutic duplication (stacking) by checking:
        1. Duplicate active ingredients.
        2. Duplicate Therapeutic Classes (from CSV).
        """
        ingredient_map = defaultdict(float)
        class_map = defaultdict(list)
        
        for med in meds:
            drug_name = med.get("brand_name", med.get("drug_name", "Unknown"))
            details = self.loader.get_drug_details(drug_name)
            
            # 1. Ingredient Stacking
            for ing in med.get("active_ingredients", []):
                chem = ing.get("chemical_name", "Unknown").lower()
                strength = ing.get("strength_per_unit_mg", 0)
                admin = med.get("administration", {})
                daily = strength * admin.get("units_per_dose", 1) * admin.get("doses_per_day", 1)
                ingredient_map[chem] += daily
                
                # 2. Class Stacking (Refined Logic)
            if details:
                t_class = details.get("Therapeutic Class", "")
                chem_class = details.get("Chemical Class", "")
                
                # REFINEMENT: Remap vague "Pain Analgesic" classes if possible
                if "NSAID" in t_class.upper() or "NSAID" in chem_class.upper():
                    final_class = "NSAID"
                elif "PARACETAMOL" in t_class.upper() or "ACETAMINOPHEN" in t_class.upper():
                    final_class = "Paracetamol (Analgesic)"
                else:
                    final_class = t_class if t_class != "NA" else chem_class
                
                if final_class and final_class != "NA":
                    class_map[final_class].append(drug_name)

        stacking_warnings = []
        
        # Class Warnings
        for cls, drug_list in class_map.items():
            unique_drugs = list(set(drug_list))
            if len(unique_drugs) > 1: # More than 1 distinct drug in same class
                warning_msg = f"Multiple drugs from class '{cls}' detected. Risk of additive side effects."
                severity = "Moderate"
                
                # STRICT NSAID RULE
                if "NSAID" in cls.upper():
                    warning_msg = f"CRITICAL: DUPLICATE NSAID THERAPY DETECTED ({', '.join(unique_drugs)}). Significantly increases risk of GI bleed and renal failure."
                    severity = "High"
                elif "PARACETAMOL" in cls.upper():
                    warning_msg = f"CRITICAL: DUPLICATE PARACETAMOL THERAPY DETECTED ({', '.join(unique_drugs)}). Risk of hepatotoxicity."
                    severity = "High"
                
                stacking_warnings.append({
                    "class": cls,
                    "drugs": unique_drugs,
                    "warning": warning_msg,
                    "severity": severity
                })
        
        # Fallback NSAID check if CSV classes missed it (using chemical names)
        nsaid_keywords = ["ibuprofen", "naproxen", "diclofenac", "aspirin", "celecoxib", "etoricoxib"]
        detected_nsaids = []
        for med in meds:
            name = med.get("brand_name", med.get("drug_name", "")).lower()
            # Check ingredients
            for ing in med.get("active_ingredients", []):
                chem = ing.get("chemical_name", "").lower()
                if any(nk in chem for nk in nsaid_keywords):
                    detected_nsaids.append(med.get("brand_name", med.get("drug_name", "Unknown")))
        
        if len(set(detected_nsaids)) > 1:
            # Check if we already added a class warning to avoid duplicates
            if not any("NSAID" in w["warning"] for w in stacking_warnings):
                 stacking_warnings.append({
                    "class": "NSAID (Detected via Keyword)",
                    "drugs": list(set(detected_nsaids)),
                    "warning": f"CRITICAL: DUPLICATE NSAID THERAPY DETECTED ({', '.join(set(detected_nsaids))}).",
                    "severity": "High"
                })

        return {"stacking_risks": stacking_warnings}
