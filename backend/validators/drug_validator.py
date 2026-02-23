"""
Drug Class Validator
Validates drug classifications against known pharmacology.
"""

from typing import Dict, Any, List
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.drug_classes import get_drug_class, validate_drug_class_claim, get_therapeutic_duplicates


class DrugClassValidator:
    """Validates drug classifications to prevent errors like 'Duloxetine is an NSAID'."""
    
    def validate_classification(self, drug: str, claimed_class: str) -> Dict[str, Any]:
        """
        Validates that a drug is correctly classified.
        
        Args:
            drug: Drug name
            claimed_class: The class the report claims this drug belongs to
        
        Returns:
            {
                "is_valid": bool or None (None if drug unknown),
                "actual_class": str or None,
                "error": str or None
            }
        """
        return validate_drug_class_claim(drug, claimed_class)
    
    def validate_report_drug_mentions(self, report_text: str) -> Dict[str, Any]:
        """
        Scans a report for drug classification mentions and validates them.
        
        Args:
            report_text: Full report text or JSON string
        
        Returns:
            {
                "has_errors": bool,
                "errors": List of error messages,
                "warnings": List of warning messages
            }
        """
        errors = []
        warnings = []
        
        # Common misclassification patterns to check
        # Format: (drug_name, incorrect_class_keywords)
        common_misclassifications = [
            ("duloxetine", ["nsaid", "anti-inflammatory"]),
            ("amitriptyline", ["nsaid"]),
            ("tramadol", ["nsaid"]),
            ("paracetamol", ["nsaid"]),  # It's an analgesic, not NSAID
        ]
        
        report_lower = report_text.lower()
        
        for drug, wrong_keywords in common_misclassifications:
            if drug in report_lower:
                for keyword in wrong_keywords:
                    if keyword in report_lower:
                        actual_class = get_drug_class(drug)
                        errors.append(
                            f"CRITICAL: {drug.title()} misclassified as {keyword.upper()}. "
                            f"Actual class: {actual_class}"
                        )
        
        return {
            "has_errors": len(errors) > 0,
            "errors": errors,
            "warnings": warnings
        }
    
    def check_therapeutic_duplication(self, drug_list: List[str]) -> Dict[str, Any]:
        """
        Identifies therapeutic duplications (multiple drugs in same class).
        
        Args:
            drug_list: List of drug names from prescription
        
        Returns:
            {
                "has_duplicates": bool,
                "duplicates": Dict mapping class -> list of drugs,
                "messages": List of human-readable messages
            }
        """
        duplicates = get_therapeutic_duplicates(drug_list)
        
        messages = []
        for drug_class, drugs in duplicates.items():
            messages.append(
                f"Therapeutic duplication: {', '.join(drugs)} are all {drug_class}s"
            )
        
        return {
            "has_duplicates": len(duplicates) > 0,
            "duplicates": duplicates,
            "messages": messages
        }
