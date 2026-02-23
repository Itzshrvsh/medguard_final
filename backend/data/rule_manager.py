import json
import os
from typing import List, Dict, Any

RULES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rules.json")

class RuleManager:
    def __init__(self):
        self.rules = self._load_rules()

    def _load_rules(self) -> Dict[str, List[Dict[str, str]]]:
        if not os.path.exists(RULES_FILE):
            return {"pharmacology": [], "contraindications": [], "definitions": [], "constraints": []}
        try:
            with open(RULES_FILE, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            print(f"Error loading rules from {RULES_FILE}. Returning empty registry.")
            return {}

    def get_all_rules_as_text(self) -> str:
        """
        Returns a formatted string of all rules for injection into LLM prompts.
        """
        text = "IMMUTABLE CLINICAL RULES (DO NOT VIOLATE):\n"
        for category, rule_list in self.rules.items():
            for r in rule_list:
                text += f"- [{r['severity']}] {r['rule']}\n"
        return text

    def add_rule(self, category: str, rule: str, severity: str = "HIGH", source: str = "SELF_CORRECTION") -> None:
        """
        Adds a new rule to the registry (Self-Improvement Mechanism).
        """
        if category not in self.rules:
            self.rules[category] = []
        
        new_id = f"{category.upper()[:5]}-{len(self.rules[category]) + 1:03d}"
        new_rule = {
            "id": new_id,
            "rule": rule,
            "severity": severity,
            "source": source
        }
        self.rules[category].append(new_rule)
        self._save_rules()

    def _save_rules(self):
        with open(RULES_FILE, 'w') as f:
            json.dump(self.rules, f, indent=2)

if __name__ == "__main__":
    rm = RuleManager()
    print(rm.get_all_rules_as_text())
