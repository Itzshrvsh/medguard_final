
import json
import requests
import sys
import os
from typing import Dict, Any, List

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from backend.utils.ollama_utils import get_model
except ImportError:
    from utils.ollama_utils import get_model

LLM_URL = "http://localhost:11434/api/generate"
MODEL_NAME = get_model()  # Auto-detect available model

class ReasoningAgent:
    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Performs a deep-dive "Chain of Thought" analysis on the clinical data.
        """
        
        prompt = f"""
        ACT AS A SENIOR CLINICAL PHARMACOLOGIST.
        
        PATIENT CONTEXT:
        Risk Level: {context.get('risk_level')}
        Findings: {json.dumps(context.get('findings', []))}
        Dosages: {json.dumps(context.get('dosages', []))}
        Simulation: {context.get('simulation')}
        Pathways: {json.dumps(context.get('risk_pathways', []))}
        Verification: {json.dumps(context.get('verification', []))}
        
        TASK:
        Perform a step-by-step clinical reasoning analysis.
        
        STEPS:
        1. Analyze the accumulative burden on organs (Liver, Kidney).
        2. Evaluate the severity of drug-drug interactions in this specific patient context.
        3. Determine if the verification evidence supports or contradicts the risk.
        4. synthesize a "Clinical Reasoning" paragraph.
        
        OUTPUT JSON ONLY:
        {{
            "chain_of_thought": "Step 1: ... Step 2: ... Step 3: ...",
            "clinical_reasoning": "The combination of X and Y in the context of Z creates specific risk...",
            "status": "Analysis Complete"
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
                return {"clinical_reasoning": "Reasoning Agent returned a list.", "chain_of_thought": str(response_json)}
                
            return response_json
        except Exception as e:
            print(f"Reasoning Agent Error: {e}")
            return {"error": str(e), "clinical_reasoning": "Automated reasoning failed. Using raw findings."}
