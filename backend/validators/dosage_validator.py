"""
Dosage Sanity Checker
Validates dosages against typical therapeutic ranges.
"""

from typing import Dict, Any, List
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.dosage_ranges import validate_dosage, get_dosage_range, format_dosage_range


class DosageSanityChecker:
    """Validates dosages to prevent calculation errors like '3300mg diclofenac'."""
    
    def validate_dosage(self, drug: str, daily_mg: float) -> Dict[str, Any]:
        """
        Validates that a dosage is within plausible range.
        
        Args:
            drug: Drug name
            daily_mg: Total daily dose in mg
        
        Returns:
            {
                "is_plausible": bool or None (None if drug unknown),
                "severity": "safe" | "high_dose" | "overdose" | "extreme" | "unknown",
                "expected_range": tuple or None,
                "message": str
            }
        """
        return validate_dosage(drug, daily_mg)
    
    def validate_report_dosages(self, report_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validates all dosages mentioned in a report.
        
        Args:
            report_data: Report dict with key_findings.dosage_cumulative_exposure
        
        Returns:
            {
                "has_errors": bool,
                "errors": List of error messages,
                "warnings": List of warning messages
            }
        """
        errors = []
        warnings = []
        
        # Extract dosage mentions from report
        dosage_entries = report_data.get("key_findings", {}).get("dosage_cumulative_exposure", [])
        
        for entry in dosage_entries:
            # Parse entry like "Paracetamol: 3300mg/day → Exceeds limit"
            # Or could be a dict if structured differently
            if isinstance(entry, str):
                # Try to extract drug name and dosage
                # Simple pattern: "DrugName: XXXmg"
                import re
                match = re.search(r'([a-zA-Z]+):\s*(\d+\.?\d*)mg', entry)
                if match:
                    drug = match.group(1)
                    dosage_mg = float(match.group(2))
                    
                    validation = self.validate_dosage(drug, dosage_mg)
                    
                    if validation["is_plausible"] is False:
                        if validation["severity"] == "extreme":
                            errors.append(
                                f"IMPLAUSIBLE DOSAGE: {drug} {dosage_mg}mg/day. "
                                f"Expected range: {format_dosage_range(drug)}"
                            )
                        elif validation["severity"] == "overdose":
                            warnings.append(
                                f"OVERDOSE: {drug} {dosage_mg}mg/day exceeds maximum. "
                                f"Expected: {format_dosage_range(drug)}"
                            )
        
        return {
            "has_errors": len(errors) > 0,
            "errors": errors,
            "warnings": warnings
        }
    
    def check_dosage_plausibility_bulk(self, dosage_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Checks plausibility for a list of dosages.
        
        Args:
            dosage_list: List of dicts with {drug: str, daily_mg: float}
        
        Returns:
            {
                "implausible_count": int,
                "implausible_dosages": List of dicts with validation results
            }
        """
        implausible = []
        
        for item in dosage_list:
            drug = item.get("drug") or item.get("ingredient")
            daily_mg = item.get("daily_mg") or item.get("daily_dose_mg")
            
            if drug and daily_mg:
                validation = self.validate_dosage(drug, daily_mg)
                if validation["is_plausible"] is False:
                    implausible.append({
                        "drug": drug,
                        "reported_dosage": daily_mg,
                        "validation": validation
                    })
        
        return {
            "implausible_count": len(implausible),
            "implausible_dosages": implausible
        }
