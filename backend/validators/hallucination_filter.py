"""
Hallucination Filter
Detects invented medical terminology in reports.
"""

from typing import Dict, Any
import sys
import os
import json

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.medical_terms import scan_for_hallucinations, is_known_hallucination


class HallucinationFilter:
    """Detects hallucinated medical terms like 'hyperaldosteric blood sugar'."""
    
    def scan_text(self, text: str) -> Dict[str, Any]:
        """
        Scans text for potential hallucinated terms.
        
        Args:
            text: Text to scan (can be full report JSON or plain text)
        
        Returns:
            {
                "has_hallucinations": bool,
                "known_invalid_terms": List of known bad terms found,
                "suspicious_terms": List of unknown terms,
                "severity": "none" | "low" | "high"
            }
        """
        return scan_for_hallucinations(text)
    
    def scan_report(self, report_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Scans a full report dict for hallucinations.
        
        Args:
            report_data: Report dictionary
        
        Returns:
            {
                "has_hallucinations": bool,
                "errors": List of error messages,
                "warnings": List of warning messages,
                "severity": "none" | "low" | "high"
            }
        """
        # Convert report to JSON string for scanning
        report_text = json.dumps(report_data, indent=2)
        
        scan_result = self.scan_text(report_text)
        
        errors = []
        warnings = []
        
        # Known invalid terms are critical errors
        for term in scan_result["known_invalid_terms"]:
            errors.append(
                f"HALLUCINATION DETECTED: '{term}' is not a valid medical term"
            )
        
        # Suspicious terms are warnings (might be false positives)
        if scan_result["suspicious_terms"]:
            warnings.append(
                f"Suspicious terms detected (verify manually): {', '.join(scan_result['suspicious_terms'][:5])}"
            )
        
        return {
            "has_hallucinations": scan_result["has_hallucinations"],
            "errors": errors,
            "warnings": warnings,
            "severity": scan_result["severity"]
        }
    
    def validate_specific_terms(self, terms_to_check: list[str]) -> Dict[str, Any]:
        """
        Checks specific terms against known hallucinations.
        
        Args:
            terms_to_check: List of terms to validate
        
        Returns:
            {
                "invalid_terms": List of terms that are known hallucinations,
                "valid_terms": List of terms that passed
            }
        """
        invalid = []
        valid = []
        
        for term in terms_to_check:
            if is_known_hallucination(term):
                invalid.append(term)
            else:
                valid.append(term)
        
        return {
            "invalid_terms": invalid,
            "valid_terms": valid
        }
