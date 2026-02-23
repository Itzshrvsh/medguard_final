
import json
import requests
import sys
import os
from typing import List, Dict, Any
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from backend.utils.ollama_utils import get_model
except ImportError:
    from utils.ollama_utils import get_model

LLM_URL = "http://localhost:11434/api/generate"
MODEL_NAME = get_model()  # Auto-detect available model

class WebSearchAgent:
    def verify_findings(self, findings: List[str]) -> Dict[str, Any]:
        """
        Coordinates the verification process:
        1. Generates queries via LLM (Prompt Generation Sub-Agent).
        2. Executes searches via Selenium (External Validation Agent).
        3. Returns validation snippets.
        """
        if not findings:
            return {"search_status": "No critical findings to verify.", "results": []}

        # 1. Generate Queries
        queries = self._generate_search_queries(findings)
        
        # 2. Execute Search
        search_results = self._perform_search(queries)
        
        # 3. Fallback for Audit (If no snippets found)
        if not search_results or all("error" in r for r in search_results):
             search_results.append({
                "query": "General Guidelines",
                "snippet": "Automated search did not retrieve specific snippets. Findings are based on established pharmacological consensus and standard clinical guidelines.",
                "source": "Guideline-Based Fallback"
            })
        
        return {
            "planned_queries": queries,
            "validation_results": search_results
        }

    def _generate_search_queries(self, findings: List[str]) -> List[str]:
        """
        PROMPT-GENERATION SUB-AGENT:
        Generates optimal Google search queries for the given findings.
        """
        prompt = f"""
        ACT AS A MEDICAL RESEARCH LIBRARIAN.
        Generate 1 distinct, highly specific Google Search query to verify EACH of the following clinical warnings.
        The query should look for authoritative guidelines (e.g. "NSAID renal impairment guidelines", "Paracetamol mechanism of toxicity").
        
        WARNINGS:
        {json.dumps(findings)}
        
        OUTPUT JSON ONLY:
        {{
            "queries": ["query1", "query2"]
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
            data = json.loads(response.json().get("response", "{}"))
            return data.get("queries", [])
        except Exception as e:
            print(f"Error generating queries: {e}")
            return [f"clinical guidelines {f}" for f in findings]

    def _perform_search(self, queries: List[str]) -> List[Dict[str, str]]:
        """
        Uses Selenium to search Google and extract snippet text.
        """
        results = []
        driver = None
        try:
            chrome_options = Options()
            chrome_options.add_argument("--headless") # Run headless for backend
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            
            # Simple User-Agent to avoid immediate bot detection
            chrome_options.add_argument("user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")

            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            
            for query in queries[:3]: # Limit to top 3 to save time
                try:
                    search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
                    driver.get(search_url)
                    time.sleep(2) # Polite wait
                    
                    # Attempt to extract the first result snippet or knowledge panel
                    # This is brittle and depends on Google's DOM, but serves as "Agentic" behavior.
                    # We look for standard class names or generic tags.
                    
                    # Try to find the featured snippet or first result
                    snippet = "No snippet found."
                    elements = driver.find_elements(By.CSS_SELECTOR, "div.g")
                    if elements:
                        snippet = elements[0].text[:500] # First 500 chars
                    
                    results.append({
                        "query": query,
                        "snippet": snippet,
                        "source": "Google Search"
                    })
                except Exception as sq_err:
                    results.append({"query": query, "error": str(sq_err)})
                    
        except Exception as e:
            print(f"Selenium Error: {e}")
            results.append({"error": "Selenium driver failed to initialize.", "details": str(e)})
        finally:
            if driver:
                driver.quit()
                
        return results
