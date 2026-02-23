"""
Logging Agent - Captures and reports errors from other agents.
Generates structured error reports for transparency and debugging.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import traceback


class LoggingAgent:
    """
    A centralized logging agent that captures errors from other agents
    and generates structured error reports.
    """
    
    def __init__(self):
        self.error_log: List[Dict[str, Any]] = []
        self.session_start = datetime.now().isoformat()
    
    def log_error(
        self,
        agent_name: str,
        error: Exception,
        input_context: Optional[Dict[str, Any]] = None,
        additional_info: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Log an error from an agent.
        
        Args:
            agent_name: Name of the agent that failed
            error: The exception that was raised
            input_context: Optional input data that was being processed
            additional_info: Any additional context about the failure
        
        Returns:
            The error record that was logged
        """
        error_record = {
            "timestamp": datetime.now().isoformat(),
            "agent_name": agent_name,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "traceback": traceback.format_exc(),
            "input_context_summary": self._summarize_context(input_context),
            "additional_info": additional_info,
            "retry_count": 0,
            "resolved": False
        }
        
        self.error_log.append(error_record)
        return error_record
    
    def log_retry(self, agent_name: str, attempt: int, max_attempts: int) -> str:
        """Log a retry attempt for an agent."""
        # Find the last error for this agent and update retry count
        for record in reversed(self.error_log):
            if record["agent_name"] == agent_name and not record["resolved"]:
                record["retry_count"] = attempt
                break
        
        return f"⚠ {agent_name} failed. Retrying ({attempt}/{max_attempts})..."
    
    def log_resolution(self, agent_name: str, resolution: str) -> None:
        """Mark an error as resolved."""
        for record in reversed(self.error_log):
            if record["agent_name"] == agent_name and not record["resolved"]:
                record["resolved"] = True
                record["resolution"] = resolution
                record["resolved_at"] = datetime.now().isoformat()
                break
    
    def _summarize_context(self, context: Optional[Dict[str, Any]]) -> str:
        """Create a safe summary of the input context."""
        if not context:
            return "No context provided"
        
        try:
            # Truncate large values for readability
            summary_parts: List[str] = []
            for key, value in context.items():
                if isinstance(value, str):
                    if len(value) > 100:
                        summary_parts.append(f"{key}: {value[:100]}...")
                    else:
                        summary_parts.append(f"{key}: {value}")
                elif isinstance(value, (list, dict)):
                    summary_parts.append(f"{key}: [{type(value).__name__} with {len(value)} items]")
                else:
                    summary_parts.append(f"{key}: {value}")
            return "; ".join(summary_parts[:5])  # Limit to first 5 keys
        except Exception:
            return "Context summarization failed"
    
    def generate_error_report(self) -> Dict[str, Any]:
        """
        Generate a comprehensive error report for the current session.
        
        Returns:
            A structured error report dictionary
        """
        total_errors = len(self.error_log)
        resolved_errors = sum(1 for e in self.error_log if e["resolved"])
        unresolved_errors = total_errors - resolved_errors
        
        # Group errors by agent
        errors_by_agent: Dict[str, List[Dict]] = {}
        for record in self.error_log:
            agent = record["agent_name"]
            if agent not in errors_by_agent:
                errors_by_agent[agent] = []
            errors_by_agent[agent].append(record)
        
        # Identify most problematic agent
        most_errors_agent = max(errors_by_agent.items(), key=lambda x: len(x[1]))[0] if errors_by_agent else None
        
        report = {
            "session_start": self.session_start,
            "report_generated_at": datetime.now().isoformat(),
            "summary": {
                "total_errors": total_errors,
                "resolved": resolved_errors,
                "unresolved": unresolved_errors,
                "most_problematic_agent": most_errors_agent
            },
            "errors_by_agent": {
                agent: {
                    "count": len(errors),
                    "error_types": list(set(e["error_type"] for e in errors)),
                    "details": [
                        {
                            "timestamp": e["timestamp"],
                            "error_type": e["error_type"],
                            "message": e["error_message"][:200],  # Truncate for report
                            "retries": e["retry_count"],
                            "resolved": e["resolved"]
                        }
                        for e in errors
                    ]
                }
                for agent, errors in errors_by_agent.items()
            },
            "unresolved_issues": [
                {
                    "agent": e["agent_name"],
                    "error": e["error_message"][:150],
                    "context": e["input_context_summary"][:100]
                }
                for e in self.error_log if not e["resolved"]
            ]
        }
        
        return report
    
    def get_error_summary_for_ui(self) -> List[str]:
        """
        Get a human-readable summary of errors for the UI log stream.
        
        Returns:
            A list of formatted error messages
        """
        messages = []
        
        if not self.error_log:
            return ["✓ No errors encountered during analysis"]
        
        for record in self.error_log:
            status = "✓ Resolved" if record["resolved"] else "❌ Unresolved"
            msg = f"{status} | {record['agent_name']}: {record['error_type']} - {record['error_message'][:80]}"
            if record["retry_count"] > 0:
                msg += f" (Retried {record['retry_count']}x)"
            messages.append(msg)
        
        return messages
    
    def clear_log(self) -> None:
        """Clear the error log for a new session."""
        self.error_log = []
        self.session_start = datetime.now().isoformat()


# Singleton instance for the application
logging_agent = LoggingAgent()
