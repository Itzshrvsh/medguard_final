"""
Consistency Checker
Validates report consistency with input data.
"""

from typing import Dict, Any, List


class ConsistencyChecker:
    """Ensures report data matches input data (e.g., patient conditions)."""
    
    def check_report(self, report: Dict[str, Any], input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validates report consistency with input data.
        
        Args:
            report: Generated report dict
            input_data: Original input data (patient_data)
        
        Returns:
            {
                "is_consistent": bool,
                "violations": List of inconsistency descriptions,
                "warnings": List of minor inconsistencies
            }
        """
        violations = []
        warnings = []
        
        # Check 1: Patient conditions consistency
        input_conditions = input_data.get("medical_history", {}).get("conditions", [])
        report_conditions = report.get("patient_overview", {}).get("relevant_conditions", [])
        
        # Handle "None" or empty arrays
        has_input_conditions = bool(input_conditions)
        has_report_conditions = bool(report_conditions) and report_conditions not in [["None"], "None", ["Not available"]]
        
        if has_input_conditions and not has_report_conditions:
            violations.append(
                f"Patient conditions missing in report. Input has: {input_conditions}, "
                f"but report shows: {report_conditions}"
            )
        elif not has_input_conditions and has_report_conditions:
            violations.append(
                f"Patient conditions appear in report but not in input. "
                f"Report claims: {report_conditions}, but input has none"
            )
        elif has_input_conditions and has_report_conditions:
            # Check if input conditions are reflected in report
            for condition in input_conditions:
                # Normalize for comparison
                condition_normalized = condition.lower().replace("_", " ")
                report_text = str(report_conditions).lower()
                
                if condition_normalized not in report_text:
                    warnings.append(
                        f"Input condition '{condition}' not clearly mentioned in report patient overview"
                    )
        
        # Check 2: Patient ID consistency
        input_patient_id = input_data.get("patient_id")
        report_patient_id = report.get("patient_overview", {}).get("patient_id")
        
        if input_patient_id and report_patient_id and input_patient_id != report_patient_id:
            violations.append(
                f"Patient ID mismatch: Input={input_patient_id}, Report={report_patient_id}"
            )
        
        # Check 3: Organ risk flags consistency
        input_organ_risks = input_data.get("medical_history", {}).get("organ_risk_flags", {})
        report_organ_risks = report.get("patient_overview", {}).get("organ_risk_factors", {})
        
        if input_organ_risks and report_organ_risks:
            for organ in ["liver", "kidney", "heart"]:
                input_status = input_organ_risks.get(organ)
                report_status = report_organ_risks.get(organ)
                
                # Check for contradictions (e.g., input says impairment, report says normal)
                if input_status and report_status:
                    if "impairment" in str(input_status).lower() and "normal" in str(report_status).lower():
                        violations.append(
                            f"Organ risk contradiction: {organ} is '{input_status}' in input "
                            f"but '{report_status}' in report"
                        )
        
        return {
            "is_consistent": len(violations) == 0,
            "violations": violations,
            "warnings": warnings
        }
    
    def check_internal_consistency(self, report: Dict[str, Any]) -> Dict[str, Any]:
        """
        Checks for internal contradictions within the report itself.
        
        Args:
            report: Generated report dict
        
        Returns:
            {
                "is_consistent": bool,
                "contradictions": List of internal contradictions found
            }
        """
        contradictions = []
        
        # Check if patient_overview conditions match what's discussed in findings
        overview_conditions = report.get("patient_overview", {}).get("relevant_conditions", [])
        
        # Get report text from various sections
        summary = str(report.get("summary", ""))
        risk_justification = str(report.get("risk_justification", ""))
        
        # Check for contradictions like "No conditions" + "patient with diabetes"
        has_no_conditions = (
            not overview_conditions or
            overview_conditions in [["None"], "None", ["Not available"], []]
        )
        
        # Look for condition mentions in text
        common_conditions = ["diabetes", "hypertension", "ckd", "kidney", "renal", "hepatic", "liver"]
        conditions_mentioned_in_text = []
        
        combined_text = (summary + " " + risk_justification).lower()
        for condition in common_conditions:
            if condition in combined_text:
                conditions_mentioned_in_text.append(condition)
        
        if has_no_conditions and conditions_mentioned_in_text:
            contradictions.append(
                f"Report claims no relevant conditions but mentions: {', '.join(conditions_mentioned_in_text)}"
            )
        
        return {
            "is_consistent": len(contradictions) == 0,
            "contradictions": contradictions
        }
