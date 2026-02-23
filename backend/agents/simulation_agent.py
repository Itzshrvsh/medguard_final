
import sys
import os
import json
import requests
from typing import Dict, Any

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

class SimulationAgent:
    def __init__(self):
        self.rule_manager = RuleManager()

    def simulate_impact(self, patient: Dict[str, Any], meds: Any) -> Dict[str, Any]:
        """
        Uses an LLM persona ('Medical Physiologist') to simulate physiological impact,
        strictly adhering to the Immutable Rule Registry.
        """
        
        rules_text = self.rule_manager.get_all_rules_as_text()
        
        prompt = f"""
        ACT AS A MEDICAL PHYSIOLOGIST.
        
        {rules_text}
        
        FORBIDDEN BEHAVIORS (STRICT):
        ❌ Inventing lab values, vitals, or outcomes (HALLUCINATION).
        ❌ Claiming effects "occurred" instead of "may occur".
        ❌ Using vague classes like "pain analgesics".
        ❌ Leaving placeholders.
        
        PATIENT PROFILE:
        Age: {patient.get('demographics', {}).get('age')}
        Conditions: {patient.get('medical_history', {}).get('conditions')}
        Organ Risks: {patient.get('medical_history', {}).get('organ_risk_flags')}
        
        MEDICATION REGIMEN:
        {json.dumps(meds, indent=2)}
        
        TASK:
        Identify "Expected Physiological Risk Pathways" based on mechanism of action.
        
        OUTPUT JSON ONLY:
        {{
            "simulation_summary": "Concise, qualitative summary of mechanistic risks.",
            "risk_pathways": [
                "Pathway 1 (e.g. Mechanism -> Outcome)", 
                "Pathway 2"
            ],
            "projected_impact": {{
                "liver": "Risk Level - Mechanism",
                "kidney": "Risk Level - Mechanism",
                "cardiovascular": "Risk Level - Mechanism"
            }},
            "self_reflection": {{
                "assumptions_made": ["List any assumptions about patient status"],
                "missing_data_impact": "How did missing vitals affect this analysis?",
                "confidence_score": "1-10 (downgrade if uncertain)"
            }}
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
            response_json = json.loads(response.json().get("response", "{}"))
            if isinstance(response_json, list):
                if response_json and isinstance(response_json[0], dict):
                    return response_json[0]
                return {"error": "LLM returned a list, expected dict", "raw": response_json}
            return response_json
        except Exception as e:
            return {"error": str(e)}
