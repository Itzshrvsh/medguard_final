
from typing import List, Dict, Any
import json
import requests
import sys
import os

# Add local directory to path if running directly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from backend.main_agent import AgentOrchestrator
    from backend.agents.reasoning_agent import ReasoningAgent
    from backend.agents.critique_agent import ConsistencyAuditor
    from backend.agents.logging_agent import logging_agent
    from backend.validators.drug_validator import DrugClassValidator
    from backend.validators.dosage_validator import DosageSanityChecker
    from backend.validators.hallucination_filter import HallucinationFilter
    from backend.validators.consistency_checker import ConsistencyChecker
    from backend.data.drug_classes import format_dosage_range
except ImportError:
    from main_agent import AgentOrchestrator
    from agents.reasoning_agent import ReasoningAgent
    from agents.critique_agent import ConsistencyAuditor
    from agents.logging_agent import logging_agent
    from validators.drug_validator import DrugClassValidator
    from validators.dosage_validator import DosageSanityChecker
    from validators.hallucination_filter import HallucinationFilter
    from validators.consistency_checker import ConsistencyChecker
    from data.drug_classes import DRUG_CLASSES

# Initialize Agents
orchestrator = AgentOrchestrator()
reasoning_agent = ReasoningAgent()
consistency_auditor = ConsistencyAuditor()

LLM_URL = "http://localhost:11434/api/generate"

# Auto-detect available Ollama model
try:
    from backend.utils.ollama_utils import get_model
except ImportError:
    from utils.ollama_utils import get_model

LLM_MODEL = get_model()  # Automatically selects best available model

def analyze_safety(patient_data: Dict[str, Any], medication_data: List[Dict[str, Any]]):
    """
    Orchestrates the safety analysis using the Self-Improving Multi-Agent System.
    Yields status messages for real-time logging.
    Returns the final report as the last yielded item.
    """
    # Clear previous session logs
    logging_agent.clear_log()
    
    try:
        # A. Run Base Orchestration (Tools)
        yield "Starting Clinical Orchestration..."
        try:
            report = orchestrator.run_analysis(patient_data, medication_data)
            
            # Check if all agents completed successfully
            all_complete = report.get("meta", {}).get("all_agents_completed", False)
            incomplete_agents = report.get("meta", {}).get("incomplete_agents", [])
            
            if all_complete:
                yield "✓ Orchestration complete - All agents finished successfully"
            else:
                yield f"⚠ Orchestration complete - Some agents failed: {', '.join(incomplete_agents)}"
                yield "  Report will be generated with available data, but may be incomplete"
        except Exception as e:
            logging_agent.log_error("Orchestrator", e, {"patient": patient_data.get("patient_id")}, "Base orchestration failed")
            yield f"❌ Orchestration failed: {e}"
            report = {"clinical_analysis": {}, "external_verification": {}, "deduplicated_findings": [], "meta": {"all_agents_completed": False}}
        
        # B. Prepare Context
        clinical = report.get("clinical_analysis", {})
        dosages = clinical.get("dosages", {}).get("dosage_analysis", [])
        simulation = clinical.get("simulation", {})
        web_verification = report.get("external_verification", {})
        deduplicated = report.get("deduplicated_findings", [])
        
        system_context = {
            "risk_level": "High" if any("CRITICAL" in w for w in deduplicated) else "Moderate",
            "findings": deduplicated,
            "dosages": [f"{d.get('ingredient', 'Unknown')} ({d.get('daily_dose_mg', 0)}mg): {d.get('assessment', 'Unknown')}" for d in dosages],
            "simulation": simulation.get("simulation_summary", "No simulation data."),
            "risk_pathways": simulation.get("risk_pathways", []),
            "verification": [r.get("snippet", "")[:150] for r in web_verification.get("validation_results", []) if "error" not in r]
        }
        
        # C. REFLEXION LOOP
        
        # Step 1: Reasoning
        yield "Running Reasoning Agent (Local AI)..."
        try:
            reasoning_result = reasoning_agent.analyze(system_context)
            clinical_logic = reasoning_result.get("clinical_reasoning", "Analysis unavailable.")
            yield "✓ Reasoning analysis complete"
        except Exception as e:
            logging_agent.log_error("Reasoning Agent", e, system_context, "Failed to perform clinical reasoning")
            yield f"⚠ Reasoning Agent failed: {e}. Falling back to raw findings."
            clinical_logic = "Reasoning failed. Analyzing based on raw findings."
        
        # Step 2: Consistency Audit
        yield "Running Consistency Auditor..."
        try:
            audit_result = consistency_auditor.audit(clinical_logic, system_context)
            feedback = audit_result.get("feedback", "No specific feedback.")
            if audit_result.get("audit_status") == "FAIL":
                violations = audit_result.get("rule_violations", [])
                hallucinations = audit_result.get("hallucinations", [])
                yield f"⚠ Audit flagged violations: {violations}"
                feedback += f"\nCRITICAL FIXES REQUIRED: Correct these rule violations: {violations}. Remove hallucinations: {hallucinations}."
            else:
                yield "✓ Consistency audit passed"
        except Exception as e:
            logging_agent.log_error("Consistency Auditor", e, {"reasoning": clinical_logic[:200]}, "Audit process failed")
            yield f"⚠ Consistency Auditor failed: {e}. Proceeding with extra caution."

            feedback = "Auditor unavailable. Ensure report strictly follows safety protocols."
        
        # Step 3a: PRE-SYNTHESIS VALIDATION
        yield "Running pre-synthesis validation..."
        
        # Extract patient info for report header
        patient_info = {
            "patient_id": patient_data.get("patient_id", "Unknown"),
            "age": patient_data.get("demographics", {}).get("age", "Unknown"),
            "sex": patient_data.get("demographics", {}).get("sex", "Unknown"),
            "conditions": patient_data.get("medical_history", {}).get("conditions", []),
            "organ_risks": patient_data.get("medical_history", {}).get("organ_risk_flags", {})
        }
        
        # Initialize validators
        drug_validator = DrugClassValidator()
        dosage_checker = DosageSanityChecker()
        
        # Extract drug names from prescription
        drug_names = []
        for med in medication_data:
            for ing in med.get("active_ingredients", []):
                chem_name = ing.get("chemical_name", "").lower()
                if chem_name:
                    drug_names.append(chem_name)
        
        # Check for therapeutic duplications
        duplication_check = drug_validator.check_therapeutic_duplication(drug_names)
        
        # Check dosage plausibility from dosage agent output
        dosage_plausibility = dosage_checker.check_dosage_plausibility_bulk(dosages)
        
        # Build validation warnings for LLM
        validation_warnings = []
        if duplication_check["has_duplicates"]:
            for msg in duplication_check["messages"]:
                validation_warnings.append(msg)
        
        if dosage_plausibility["implausible_count"] > 0:
            for item in dosage_plausibility["implausible_dosages"]:
                validation_warnings.append(
                    f"DOSAGE WARNING: {item['drug']} {item['reported_dosage']}mg/day - {item['validation']['message']}"
                )
        
        yield f"✓ Pre-validation complete ({len(validation_warnings)} warnings)"
        
        # Step 3b: Synthesis Prompt (Data-Driven & Precise)
        yield "Synthesizing Final Safety Report..."
        
        prompt = f"""
        YOU ARE MEDGUARD, A CLINICAL INTELLIGENCE SYSTEM.
        
        CRITICAL INSTRUCTION:
        You are writing a **Clinical Decision Support Report**. This is NOT creative writing.
        - SHOW YOUR MATH (e.g., "Paracetamol: 500×4 + 650×2 = 3300mg/day")
        - NAME SPECIFIC DRUGS (e.g., "Duplicate NSAIDs: Voveran + Brufen")
        - USE PRECISE LANGUAGE (avoid "consider", "may", "might" without context)
        - ANCHOR EVERY CLAIM TO THE DATA BELOW
        - SEPARATE MECHANISMS: Liver risks vs Kidney risks vs GI risks (do NOT conflate)
        
        CRITICAL CLINICAL SAFETY RULES:
        ❌ NEVER say "Discontinue Paracetamol" or "Discontinue NSAIDs"
        ✅ ALWAYS say "Discontinue DUPLICATE products" or "Reduce total daily dose"
        
        ❌ NEVER say "Liver and kidney burden" (too vague)
        ✅ ALWAYS separate: "Paracetamol → Liver risk" and "NSAIDs → Kidney risk"
        
        ❌ NEVER say "Monitor liver and kidney function" (too generic)
        ✅ ALWAYS specify labs: "Monitor AST/ALT" or "Monitor serum creatinine, eGFR"
        
        ONE-LINE RULE TO REMEMBER:
        > Never stop a drug when the real problem is duplication or dose stacking. Fix the duplication first.
        
        ⚠️ VALIDATION WARNINGS FROM PRE-CHECKS:
        {json.dumps(validation_warnings, indent=2) if validation_warnings else "No warnings"}
        
        🚫 FORBIDDEN TERMS (NEVER USE THESE - THEY ARE HALLUCINATIONS):
        - "hyperaldosteric"
        - "hyperalderic"
        - "altitude in blood sugar"
        - "altitude sugar"
        ANY use of these terms will invalidate the report.
        
        ✅ VERIFIED DRUG CLASSIFICATIONS (USE THESE, NOT YOUR OWN):
        For drugs in this prescription, use these EXACT classifications:
        {json.dumps({drug: DRUG_CLASSES.get(drug, "Unknown") for drug in drug_names[:10]}, indent=2)}
        
        PATIENT DATA:
        {json.dumps(patient_info, indent=2)}
        
        INPUT DATA (GROUND TRUTH):
        {json.dumps(system_context, indent=2)}
        
        DEEP REASONING (Context):
        "{clinical_logic}"
        
        COMPLIANCE AUDIT (MUST ADDRESS):
        "{feedback}"
        
        TASK:
        Generate the "MedGuard Safety Analysis Report" using the EXACT structure below.
        Fill in ALL fields with computed, specific values. DO NOT leave placeholders.
        
        CRITICAL JSON FORMAT REQUIREMENT:
        - Return ONLY the JSON object shown below
        - Do NOT wrap the JSON in any additional text or objects
        - Start directly with the opening brace {{ 
        
        STRICT OUTPUT STRUCTURE (JSON):
        {{
            "patient_overview": {{
                "patient_id": "{patient_info['patient_id']}",
                "age_sex": "{patient_info['age']} / {patient_info['sex']}",
                "relevant_conditions": {json.dumps(patient_info['conditions'])},
                "organ_risk_factors": {{
                    "liver": "{patient_info['organ_risks'].get('liver', 'Not specified')}",
                    "kidney": "{patient_info['organ_risks'].get('kidney', 'Not specified')}",
                    "cardiovascular": "{patient_info['organ_risks'].get('heart', 'Not specified')}"
                }}
            }},
            "summary": "A concise, factual overview stating: what is duplicated or excessive, which organs are at risk, and why this matters for this patient. Use calculated values.",
            "risk_level": "High",
            "risk_justification": "One-line explanation linking the risk level to specific findings (e.g., overdose, duplication, patient-specific risk).",
            "key_findings": {{
                "therapeutic_duplication": [
                    "List duplicate active ingredients or drug classes with brand names"
                ],
                "dosage_cumulative_exposure": [
                    "Drug/Chemical: Total daily dose → Safety status (e.g., 'Paracetamol: 3300mg/day → Exceeds 3000mg preferred limit')"
                ],
                "patient_specific_risks": [
                    "Risks related to renal function, liver function, cardiovascular status, age, etc."
                ],
                "drug_drug_interactions": [
                    "Interaction pair → Mechanism → Clinical relevance (leave empty array if none)"
                ]
            }},
            "clinical_implications": "Brief explanation of potential consequences if the issues are not addressed (e.g., hepatotoxicity, renal injury, GI bleeding, BP destabilization).",
            "recommendations": [
                "What to stop (e.g., duplicate agents)",
                "What to limit or adjust (e.g., dose reductions)",
                "What to avoid (e.g., concurrent NSAIDs)",
                "What to monitor (labs, vitals)",
                "Optional alternatives (non-NSAID analgesics, gastroprotection, etc.)"
            ],
            "monitoring_plan": {{
                "liver": "AST/ALT if paracetamol exposure is significant",
                "kidney": "Serum creatinine, eGFR if NSAID use or renal risk",
                "blood_pressure_other": "BP monitoring if NSAID use, especially with hypertension"
            }},
            "limitations": "Note any missing data, assumptions, or areas where clinical judgment is required.",
            "disclaimer": "This report is generated by an AI-assisted clinical decision support system and is intended for informational purposes only. It does not replace professional medical judgment. Consult a qualified healthcare provider before making treatment decisions."
        }}
        
        FORMATTING RULES:
        1. Every dose claim MUST show the calculation (e.g., "500mg × 4 doses = 2000mg").
        2. Every duplication MUST name the specific brand names (e.g., "Calpol + Dolo").
        3. Separate liver risks (paracetamol) from kidney risks (NSAIDs) from GI risks (NSAIDs).
        4. Never recommend stopping a therapeutic class when duplication is the issue.
        5. Specify exact lab tests (AST/ALT, not "liver function"; creatinine/eGFR, not "kidney function").
        6. If you cannot calculate a dose, state "Dose information incomplete" instead of guessing.
        7. Use mechanisms in risk pathways (glutathione depletion, prostaglandin suppression, etc.).
        8. DO NOT LEAVE ANY FIELD EMPTY OR WITH PLACEHOLDER TEXT.
        """

        
        # RETRY LOOP FOR LLM SYNTHESIS
        max_retries = 2
        result = None
        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    yield f"Retrying synthesis (Attempt {attempt + 1})..."
                
                payload = {
                    "model": LLM_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "format": "json"
                }
                response = requests.post(LLM_URL, json=payload, timeout=60)
                response.raise_for_status()
                raw_response = response.json().get("response", "{}")
                
                result = json.loads(raw_response)
                
                # Handle malformed JSON where LLM wraps the response in an extra object
                if isinstance(result, dict) and not result.get("summary"):
                    if len(result) == 1:
                        wrapped_key = list(result.keys())[0]
                        potential_data = result[wrapped_key]
                        if isinstance(potential_data, dict) and potential_data.get("summary"):
                            result = potential_data
                
                # POST-SYNTHESIS VALIDATION
                if isinstance(result, dict) and result.get("summary"):
                    # Basic placeholder check
                    if "[" in result["summary"] and "]" in result["summary"]:
                         raise ValueError("Placeholder leakage detected in summary")
                    
                    # VALIDATION 1: Hallucination Detection
                    hallucination_filter = HallucinationFilter()
                    hallucination_result = hallucination_filter.scan_report(result)
                    
                    if hallucination_result["has_hallucinations"]:
                        if hallucination_result["severity"] == "high":
                            # Known hallucinations - reject and retry
                            raise ValueError(f"Hallucinations detected: {hallucination_result['errors']}")
                        else:
                            # Suspicious terms - warn but proceed
                            yield f"⚠ Hallucination warning: {hallucination_result['warnings']}"
                    
                    # VALIDATION 2: Drug Classification Check
                    drug_class_result = drug_validator.validate_report_drug_mentions(json.dumps(result))
                    if drug_class_result["has_errors"]:
                        # Critical drug misclassification - reject and retry
                        raise ValueError(f"Drug misclassification: {drug_class_result['errors']}")
                    
                    # VALIDATION 3: Dosage Plausibility Check
                    dosage_result = dosage_checker.validate_report_dosages(result)
                    if dosage_result["has_errors"]:
                        yield f"⚠ Dosage concerns: {dosage_result['errors']}"
                    
                    # VALIDATION 4: Consistency Check
                    consistency_check = ConsistencyChecker()
                    consistency_result = consistency_check.check_report(result, patient_info)
                    
                    if not consistency_result["is_consistent"]:
                        yield f"⚠ Consistency violations: {consistency_result['violations']}"
                        # Log but don't reject - might be acceptable with context
                    
                    logging_agent.log_resolution("AI Synthesis", f"Successfully generated report on attempt {attempt + 1}")
                    break
                else:
                    raise ValueError("Invalid report structure")
                    
            except Exception as e:
                logging_agent.log_error("AI Synthesis", e, {"attempt": attempt + 1}, f"Synthesis attempt {attempt + 1} failed")
                yield logging_agent.log_retry("AI Synthesis", attempt + 1, max_retries)
                if attempt == max_retries - 1:
                     yield "❌ AI Synthesis failed after retries. Using fallback report."
                else:
                     import time
                     time.sleep(2)
        
        if not result or not isinstance(result, dict) or not result.get("summary"):
            result = {
                "patient_overview": patient_info,
                "summary": "AI Synthesis Failed. AUTOMATED FALLBACK REPORT.",
                "risk_level": system_context["risk_level"],
                "risk_justification": "Fallback report generated due to synthesis failure",
                "key_findings": {
                    "therapeutic_duplication": [w for w in system_context["findings"] if "Duplication" in w or "NSAID" in w],
                    "dosage_cumulative_exposure": system_context.get("dosages", []),
                    "patient_specific_risks": [w for w in system_context["findings"] if "Patient" in w or "renal" in w.lower()],
                    "drug_drug_interactions": []
                },
                "clinical_implications": "Clinical review required due to synthesis failure.",
                "recommendations": ["Clinical Review Required (Synthesis Failed)"],
                "monitoring_plan": {"liver": "Review required", "kidney": "Review required", "blood_pressure_other": "Review required"},
                "limitations": "Automated synthesis failed. Fallback report generated from raw agent data.",
                "disclaimer": "System Failure Fallback. Consult healthcare provider."
            }
        
        # Yield error summary from logging agent
        error_summary = logging_agent.get_error_summary_for_ui()
        if error_summary and error_summary[0] != "✓ No errors encountered during analysis":
            yield "📋 Error Report:"
            for error_line in error_summary:
                yield f"   {error_line}"
        
        yield "✓ Safety report finalized"
        yield result

    except Exception as e:
        logging_agent.log_error("System", e, {"stage": "top-level"}, "Critical system error")
        yield f"❌ System Error: {str(e)}"
        
        # Generate and yield error report
        error_report = logging_agent.generate_error_report()
        yield f"📋 Error Report: {error_report['summary']['total_errors']} errors encountered"
        
        yield {
            "patient_overview": {},
            "summary": f"System Error during analysis: {str(e)}",
            "risk_level": "Unknown",
            "risk_justification": "Analysis could not be completed",
            "key_findings": {"therapeutic_duplication": [], "dosage_cumulative_exposure": [], "patient_specific_risks": [], "drug_drug_interactions": []},
            "clinical_implications": "Analysis failed. Manual review required.",
            "recommendations": ["Contact Support", "Perform manual clinical review"],
            "monitoring_plan": {},
            "limitations": f"System error: {str(e)}",
            "disclaimer": "System error fallback report.",
            "error_report": error_report
        }

