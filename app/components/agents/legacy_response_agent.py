from typing import Dict, Any
import importlib.util
from pathlib import Path

try:
    from .base import Agent
except Exception:
    base_path = Path(__file__).resolve().parent
    base_spec = importlib.util.spec_from_file_location("agents_base", base_path / "base.py")
    base_module = importlib.util.module_from_spec(base_spec)
    base_spec.loader.exec_module(base_module)
    Agent = base_module.Agent


class LegacyResponseAgent(Agent):
    """Behavior-preserving agent that calls existing handler methods."""

    name = "response"

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        llm = context["llm"]
        intent = context["intent"]
        session_id = context["session_id"]
        query = context["query"]
        session = context["session"]
        query_info = context["query_info"]

        if context.get("blocked_response"):
            return {"response": context["blocked_response"]}

        if intent == "comparison":
            result = llm._handle_comparison(session_id, query, session, query_info)
        elif intent == "recommendation":
            result = llm._handle_recommendation(session_id, query, session, query_info)
        elif intent == "therapy":
            result = llm._handle_therapy(session_id, query, session, query_info)
        else:
            result = llm._handle_general(session_id, query, session, query_info)

        # Attach evidence coverage and agent outputs if available
        if isinstance(result, dict) and "payload" in result:
            coverage = context.get("evidence_coverage")
            if coverage:
                result["payload"]["evidence_coverage"] = coverage
            if context.get("intake_missing"):
                result["payload"]["intake_missing"] = context.get("intake_missing")
            if context.get("evidence_docs"):
                result["payload"]["evidence_docs"] = [
                    {
                        "title": getattr(d, "metadata", {}).get("chapter_title") or getattr(d, "metadata", {}).get("title"),
                        "source": getattr(d, "metadata", {}).get("source") or getattr(d, "metadata", {}).get("book_title"),
                        "document_type": getattr(d, "metadata", {}).get("document_type"),
                    }
                    for d in context.get("evidence_docs", [])[:5]
                ]
            if context.get("citations_grouped"):
                result["payload"]["citations"] = context.get("citations_grouped")
                result["payload"]["citations_summary"] = context.get("citations_summary", {})
            if context.get("evidence_map"):
                result["payload"]["evidence_map"] = context.get("evidence_map")
            if context.get("baseline_targets") and "baseline_targets" not in result["payload"]:
                result["payload"]["baseline_targets"] = context.get("baseline_targets")
            if context.get("therapeutic_adjustments") and "therapeutic_adjustments" not in result["payload"]:
                result["payload"]["therapeutic_adjustments"] = context.get("therapeutic_adjustments")
            if context.get("drug_interactions") and "drug_nutrient_interactions" not in result["payload"]:
                result["payload"]["drug_nutrient_interactions"] = context.get("drug_interactions")
            if context.get("agent_meal_plan") and "meal_plan" not in result["payload"]:
                result["payload"]["meal_plan"] = context.get("agent_meal_plan")

            # Tighten citation expectation for therapy/recommendation
            intent = context.get("intent")
            if intent in {"therapy", "recommendation"} and not result["payload"].get("citations"):
                result["payload"]["citation_warning"] = "No citations were attached; verify retrieval and sources."
        return {"response": result}
