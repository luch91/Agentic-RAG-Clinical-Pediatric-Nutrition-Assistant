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


class ComparisonResponseAgent(Agent):
    name = "comparison_response"

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        llm = context.get("llm")
        session = context.get("session", {})
        if not llm:
            return {}

        # Agent-native: if evidence docs exist, return snippets; otherwise fallback
        docs = context.get("evidence_docs") or []
        if not docs:
            return {
                "response": llm._handle_comparison(
                    context["session_id"],
                    context["query"],
                    session,
                    context["query_info"],
                )
            }

        snippets = []
        for d in docs[:5]:
            snippets.append({
                "title": getattr(d, "metadata", {}).get("chapter_title") or getattr(d, "metadata", {}).get("title", ""),
                "source": getattr(d, "metadata", {}).get("source") or getattr(d, "metadata", {}).get("book_title", ""),
                "text_snippet": (d.page_content[:400] if getattr(d, "page_content", None) else "")
            })

        payload = {
            "query_type": "comparison",
            "mode": "agent_snippets",
            "snippets": snippets,
            "summary_text": "Retrieved relevant sections for comparison.",
            "followup": "Would you like summarized contrasts, source citations, or direct quotes?",
            "compliance": llm._build_compliance_block(session, "comparison"),
        }
        return {"response": {"status": "ok", "payload": payload}}
