
import sys
import os
import json
import requests
from typing import Dict, Any, List

# Add local directory to path if running directly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from backend.data.rule_manager import RuleManager
    from backend.utils.ollama_utils import get_model
except ImportError:
    from data.rule_manager import RuleManager
    from utils.ollama_utils import get_model

LLM_URL = "http://localhost:11434/api/generate"
MODEL_NAME = get_model()  # Auto-detect available model

class ConsistencyAuditor:
    def __init__(self):
        self.rule_manager = RuleManager()

    def audit(self, reasoning: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Strictly audits the reasoning against the Immutable Rule Registry and Ground Truth.
        Enforces 'Output Quality Gates'.
        """
        
        rules_text = self.rule_manager.get_all_rules_as_text()
        
        prompt = f"""
        ACT AS A CLINICAL COMPLIANCE AUDITOR.
        
        IMMUTABLE RULES (VIOLATION = FAIL):
        {rules_text}
        
        OUTPUT QUALITY GATES:
        ✓ No internal contradictions.
        ✓ Every risk has a stated mechanism.
        ✓ Every recommendation maps to a warning.
        ✓ Risk level is justified explicitly.
        ✓ Language is clinical, precise, and conservative.
        
        GROUND TRUTH DATA:
        Findings: {json.dumps(context.get('findings', []))}
        Dosages: {json.dumps(context.get('dosages', []))}
        Vitals: {json.dumps(context.get('vitals', 'Not Provided'))}
        
        PROPOSED ANALYSIS:
        "{reasoning}"
        
        TASK:
        Audit the analysis. If ANY rule or gate is violated, FAIL the report.
        
        OUTPUT JSON ONLY:
        {{
            "audit_status": "PASS/FAIL",
            "rule_violations": ["List specific rules violated (e.g. PHARM-001)"],
            "hallucinations": ["List any invented data"],
            "missing_warnings": ["List missed high-risk findings"],
            "feedback": "Specific instructions for the Synthesis Agent to fix the report.",
            "suggested_new_rules": ["Propose a new rule if an edge case was found (Self-Improvement)"]
        }}
        """
        
        try:
            payload = {
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": False,
                "format": "json"
            }
            response = requests.post(LLM_URL, json=payload)
            response.raise_for_status()
            
            # Robust Return Handling
            response_json = json.loads(response.json().get("response", "{}"))
            if isinstance(response_json, list):
                if response_json and isinstance(response_json[0], dict):
                    return response_json[0]
                return {"audit_status": "FAIL", "feedback": f"Auditor returned invalid format: {str(response_json)}"}

            return response_json
        except Exception as e:
            print(f"Consistency Auditor Error: {e}")
            return {"audit_status": "FAIL", "feedback": "Auditor unavailable. Assuming Fail for safety."}
