
import sys
import os
import json
import requests
from typing import List, Dict, Any

# Add local directory to path if running directly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from backend.data.med_data_loader import loader
    from backend.data.rule_manager import RuleManager
    from backend.utils.ollama_utils import get_model
except ImportError:
    from data.med_data_loader import loader
    from data.rule_manager import RuleManager
    from utils.ollama_utils import get_model

LLM_URL = "http://localhost:11434/api/generate"
MODEL_NAME = get_model()  # Auto-detect available model 

class InteractionAgent:
    def __init__(self):
        self.loader = loader
        self.rule_manager = RuleManager()

    def check_interaction(self, drugs: List[str]) -> Dict[str, Any]:
        """
        Takes a list of drug names, enriches them with CSV data (Class/Action),
        and prompts the LLM to find interactions, strictly adhering to rules.
        """
        drug_profiles = []
        for drug in drugs:
            details = self.loader.get_drug_details(drug)
            if details:
                profile = {
                    "name": drug,
                    "chemical_class": details.get("Chemical Class", "Unknown"),
                    "therapeutic_class": details.get("Therapeutic Class", "Unknown"),
                    "action_class": details.get("Action Class", "Unknown")
                }
            else:
                profile = {"name": drug, "note": "Not found in local DB"}
            drug_profiles.append(profile)

        rules_text = self.rule_manager.get_all_rules_as_text()

        # Construct Prompt for LLM
        prompt = f"""
        ACT AS A CLINICAL PHARMACOLOGIST.
        
        {rules_text}
        
        FORBIDDEN BEHAVIORS (STRICT):
        ❌ Confusing "Therapeutic Duplication" with "Interaction".
        ❌ Inventing interactions not based on mechanism.
        ❌ Listing "Potential" without mechanism.
        
        Analyze the following drug list for potential Drug-Drug Interactions (DDIs).
        
        DRUG PROFILES (Enriched from Database):
        {json.dumps(drug_profiles, indent=2)}
        
        TASK:
        Identify any significant interactions based on the provided classes.
        
        OUTPUT JSON ONLY:
        {{
            "interactions": [
                {{
                    "drug1": "Name",
                    "drug2": "Name",
                    "mechanism": "Short explanation",
                    "severity": "High/Moderate/Low",
                    "description": "Clinical detail"
                }}
            ],
            "self_reflection": {{
                "did_i_flag_duplication": "Yes/No (Must be No)",
                "rules_ignored": "None/List"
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
            
            # Robust Return Handling
            response_json = json.loads(response.json().get("response", "{}"))
            if isinstance(response_json, list):
                if response_json and isinstance(response_json[0], dict):
                    return response_json[0]
                return {"interactions": [], "error": "LLM returned list"}
                
            return response_json
        except Exception as e:
            return {"error": str(e), "interactions": []}
