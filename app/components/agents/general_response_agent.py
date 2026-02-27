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


class GeneralResponseAgent(Agent):
    name = "general_response"

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        llm = context.get("llm")
        session = context.get("session", {})
        if not llm:
            return {}

        docs = context.get("evidence_docs") or []
        if not docs:
            return {
                "response": llm._handle_general(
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
                "text_snippet": (d.page_content[:500] if getattr(d, "page_content", None) else "")
            })

        payload = {
            "query_type": "general",
            "summary_text": "Educational answer synthesized from retrieved evidence.",
            "snippets": snippets,
            "followup": "Would you like references, more depth, or practical suggestions?",
        }
        if hasattr(llm, "_build_compliance_block"):
            payload["compliance"] = llm._build_compliance_block(session, "general")
        return {"response": {"status": "ok", "payload": payload}}
