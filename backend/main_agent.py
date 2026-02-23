
import json
from typing import Dict, Any, List

try:
    from backend.agents.interaction_agent import InteractionAgent
    from backend.agents.dosage_agent import DosageAgent
    from backend.agents.stacking_agent import StackingAgent
    from backend.agents.simulation_agent import SimulationAgent
    from backend.agents.web_search_agent import WebSearchAgent
except ImportError:
    from agents.interaction_agent import InteractionAgent
    from agents.dosage_agent import DosageAgent
    from agents.stacking_agent import StackingAgent
    from agents.simulation_agent import SimulationAgent
    from agents.web_search_agent import WebSearchAgent

class AgentOrchestrator:
    def __init__(self):
        self.interaction_agent = InteractionAgent()
        self.dosage_agent = DosageAgent()
        self.stacking_agent = StackingAgent()
        self.simulation_agent = SimulationAgent()
        self.web_search_agent = WebSearchAgent()
        self.max_retries = 3
        self.retry_delay = 2  # seconds
    
    def _run_with_retry(self, agent_name: str, agent_func, *args, **kwargs) -> Dict[str, Any]:
        """
        Runs an agent function with retry logic.
        Ensures the agent completes successfully or exhausts all retries.
        
        Args:
            agent_name: Human-readable agent name for logging
            agent_func: Agent function to call
            *args, **kwargs: Arguments to pass to agent function
        
        Returns:
            Agent results dict (may include 'error' and 'incomplete' flags if all retries failed)
        """
        import time
        
        for attempt in range(1, self.max_retries + 1):
            try:
                print(f"Running {agent_name}... (Attempt {attempt}/{self.max_retries})")
                result = agent_func(*args, **kwargs)
                
                # Check if result has error flag (agent-specific)
                if "error" in result:
                    raise Exception(result["error"])
                
                print(f"✓ {agent_name} completed successfully")
                return result
                
            except Exception as e:
                print(f"❌ {agent_name} failed on attempt {attempt}/{self.max_retries}: {e}")
                
                if attempt < self.max_retries:
                    print(f"   Retrying in {self.retry_delay} seconds...")
                    time.sleep(self.retry_delay)
                else:
                    print(f"   ⚠️  {agent_name} EXHAUSTED ALL RETRIES. Proceeding with incomplete data.")
                    return {
                        "error": str(e),
                        "incomplete": True,
                        "agent": agent_name
                    }
        
        # Should never reach here, but safety fallback
        return {"error": "Unknown error", "incomplete": True, "agent": agent_name}

    def run_analysis(self, patient_data: Dict[str, Any], medication_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Orchestrates the multi-agent analysis flow.
        """
        
        # 1. Extract Drug Names
        drug_names = [
            med.get("brand_name", med.get("drug_name", "Unknown")) 
            for med in medication_data
        ]
        
        # 2. Sequential Agent Execution with Retry Logic
        print("\n=== Starting Agent Orchestration ===")
        
        dosage_results = self._run_with_retry(
            "Dosage Agent",
            self.dosage_agent.analyze_dosages,
            medication_data,
            patient_data
        )
        if "incomplete" in dosage_results:
            dosage_results["dosage_analysis"] = []
        
        stacking_results = self._run_with_retry(
            "Stacking Agent",
            self.stacking_agent.analyze_stacking,
            medication_data
        )
        if "incomplete" in stacking_results:
            stacking_results["stacking_risks"] = []
        
        interaction_results = self._run_with_retry(
            "Interaction Agent",
            self.interaction_agent.check_interaction,
            drug_names
        )
        if "incomplete" in interaction_results:
            interaction_results["interactions"] = []
        
        simulation_results = self._run_with_retry(
            "Simulation Agent",
            self.simulation_agent.simulate_impact,
            patient_data,
            medication_data
        )
        if "incomplete" in simulation_results:
            simulation_results["simulation_summary"] = "Simulation unavailable due to error."
            simulation_results["risk_pathways"] = []
        
        print("\n=== Agent Orchestration Complete ===")
        print(f"  Dosage: {'✓ Complete' if 'incomplete' not in dosage_results else '⚠ Incomplete'}")
        print(f"  Stacking: {'✓ Complete' if 'incomplete' not in stacking_results else '⚠ Incomplete'}")
        print(f"  Interactions: {'✓ Complete' if 'incomplete' not in interaction_results else '⚠ Incomplete'}")
        print(f"  Simulation: {'✓ Complete' if 'incomplete' not in simulation_results else '⚠ Incomplete'}")
        print()
        
        # 3. Identify Critical Findings for Web Verification
        # For now, we verify anything marked "CRITICAL" or "High Risk"
        critical_findings = []
        for d in dosage_results.get("dosage_analysis", []):
            if "CRITICAL" in d.get("assessment", "") or "High" in d.get("assessment", ""):
                critical_findings.append(f"Verify dosage safety for {d.get('drug', 'unknown')} ({d.get('daily_dose_mg', 0)}mg)")
                
        for i in interaction_results.get("interactions", []):
            if i.get("severity", "").lower() in ["high", "severe"]:
                 critical_findings.append(f"Verify interaction between {i.get('drug1', 'drug A')} and {i.get('drug2', 'drug B')}")

        
        print("\nRunning Web Search Agent...")
        web_results = self._run_with_retry(
            "Web Search Agent",
            self.web_search_agent.verify_findings,
            critical_findings
        )
        if "incomplete" in web_results:
            web_results["validation_results"] = []
        
        print(f"  Web Search: {'✓ Complete' if 'incomplete' not in web_results else '⚠ Incomplete'}")
        
        # 4. Synthesize Final Report with Deduplication
        
        # Deduplicate Logic (New for Audit Fix)
        def is_duplicate(new_warning: str, existing_warnings: List[str]) -> bool:
            nw = new_warning.lower()
            for ew in existing_warnings:
                ew_lower = ew.lower()
                # Check for high overlap or containment
                if nw in ew_lower or ew_lower in nw:
                    return True
                # Specific check for NSAID duplication
                if "duplicate nsaid" in nw and "duplicate nsaid" in ew_lower:
                    return True
            return False

        all_warnings = []
        # Gather all findings
        for i in interaction_results.get("interactions", []):
            all_warnings.append(f"INTERACTION: {i.get('drug1')} + {i.get('drug2')}")
        for s in stacking_results.get("stacking_risks", []):
            all_warnings.append(s.get("warning"))
        for d in dosage_results.get("dosage_analysis", []):
            if d.get("assessment") != "Safe":
                all_warnings.append(f"DOSAGE: {d.get('ingredient')} - {d.get('assessment')}")

        unique_warnings = []
        for w in all_warnings:
            if not is_duplicate(w, unique_warnings):
                unique_warnings.append(w)

        # Check for incomplete agents
        incomplete_agents = []
        if "incomplete" in dosage_results:
            incomplete_agents.append("Dosage")
        if "incomplete" in stacking_results:
            incomplete_agents.append("Stacking")
        if "incomplete" in interaction_results:
            incomplete_agents.append("Interaction")
        if "incomplete" in simulation_results:
            incomplete_agents.append("Simulation")
        if "incomplete" in web_results:
            incomplete_agents.append("WebSearch")
        
        final_report = {
            "meta": {
                "agent_version": "1.0",
                "agents_used": ["Dosage", "Stacking", "Interaction", "Simulation", "WebSearch"],
                "incomplete_agents": incomplete_agents,
                "all_agents_completed": len(incomplete_agents) == 0
            },
            "clinical_analysis": {
                "dosages": dosage_results,
                "stacking": stacking_results,
                "interactions": interaction_results,
                "simulation": simulation_results
            },
            "deduplicated_findings": unique_warnings,
            "external_verification": web_results,
            "summary": self._generate_summary(dosage_results, interaction_results, simulation_results)
        }
        
        return final_report

    def _generate_summary(self, dosage, interaction, simulation):
        # A simple summarizer, in production this could be another LLM call
        issues = []
        for d in dosage.get("dosage_analysis", []):
            if "SAFE" not in d["assessment"]:
                issues.append(f"{d['drug']}: {d['assessment']}")
        
        int_count = len(interaction.get("interactions", []))
        if int_count > 0:
            issues.append(f"{int_count} Potential Drug Interactions identified.")
            
        sim_summary = simulation.get("simulation_summary", "No simulation data.")
        
        if not issues:
            return "No critical issues identified. Regimen appears safe."
        
        return f"CRITICAL ATTENTION REQUIRED: {'; '.join(issues)}. SIMULATION NOTE: {sim_summary}"

# Entry point for testing
if __name__ == "__main__":
    import sys
    # Mock data loading for test
    pass
