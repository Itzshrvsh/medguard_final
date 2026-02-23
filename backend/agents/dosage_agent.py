
from typing import Dict, Any, List

class DosageAgent:
    def analyze_dosages(self, medication_data: List[Dict[str, Any]], patient_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyzes dosages for safety based on standard limits and patient factors.
        Calculates CUMULATIVE dosage across all meds.
        """
        from collections import defaultdict
        
        cumulative_dosages = defaultdict(float)
        drug_sources = defaultdict(list)
        
        # 1. Calculate Cumulative Dosages
        for med in medication_data:
            drug_name = med.get("brand_name", med.get("drug_name", "Unknown"))
            admin = med.get("administration", {})
            ingredients = med.get("active_ingredients", [])
            
            for ing in ingredients:
                chem_name = ing.get("chemical_name", "Unknown").lower()
                strength = ing.get("strength_per_unit_mg", 0)
                units = admin.get("units_per_dose", 1)
                freq = admin.get("doses_per_day", 1)
                
                daily_mg = strength * units * freq
                cumulative_dosages[chem_name] += daily_mg
                drug_sources[chem_name].append(f"{drug_name} ({daily_mg}mg)")

        results = []
        patient_weight = patient_data.get("demographics", {}).get("weight_kg", 70)

        # 2. Assess Cumulative Dosages
        for chem, total_mg in cumulative_dosages.items():
            assessment = "Safe"
            is_risk = False
            
            # --- Paracetamol Logic ---
            if "paracetamol" in chem:
                if total_mg > 4000:
                    assessment = f"CRITICAL OVERDOSE (>4000mg)"
                    is_risk = True
                elif total_mg > 3000:
                    assessment = "High Dose (Caution)"
                    is_risk = True
            
                # Pediatric/Weight Check
                if patient_weight < 40:
                     safe_limit = 15 * patient_weight
                     if total_mg > safe_limit:
                         assessment = f"Overdose for Weight {patient_weight}kg (> {safe_limit}mg)"
                         is_risk = True

            # --- Renal / NSAID Logic ---
            # Using simple keyword matching for "ibuprofen", "naproxen", etc. or "nsaid" if in name
            # Ideally, we should use the CSV class map, but for robustness we stick to known chemical names here 
            # or rely on StackingAgent for Class-based checks. 
            # However, the user asked for "Dosage & Chemical Load" to apply modifiers.
            
            nsaids = ["ibuprofen", "naproxen", "diclofenac", "celecoxib", "aspirin", "etoricoxib"]
            is_nsaid = any(nsaid in chem for nsaid in nsaids)
            
            has_renal_risk = patient_data.get('medical_history', {}).get('organ_risk_flags', {}).get('kidney', False)
            
            if is_nsaid and has_renal_risk:
                assessment = f"RELATIVE CONTRAINDICATION: NSAID in Renal Risk Patient"
                is_risk = True

            results.append({
                "drug": "Aggregated", 
                "ingredient": chem,
                "daily_dose_mg": total_mg,
                "sources": drug_sources[chem],
                "assessment": assessment,
                "risk_status": "CRITICAL" if "CRITICAL" in assessment else ("WARNING" if is_risk else "SAFE")
            })
                
        return {"dosage_analysis": results}
