from typing import Dict, Any, List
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

from app.components.hybrid_retriever import filtered_retrieval, filtered_retrieval_by_priority, get_retrieval_statistics


class RetrievalAgent(Agent):
    """Retrieve evidence for a specific step and update context evidence bundle."""

    def __init__(self, name: str, intent: str, step: str):
        self.name = name
        self.intent = intent
        self.step = step

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        query = context.get("query", "")
        docs: List[Any] = []
        try:
            if self.intent in {"therapy", "recommendation"}:
                docs = filtered_retrieval_by_priority(query, intent=self.intent, step=self.step, k=5)
            elif self.intent == "comparison":
                docs = filtered_retrieval_by_priority(query, intent="comparison", step="primary", k=5)
            else:
                docs = filtered_retrieval_by_priority(query, intent="general", step="primary", k=5)
        except Exception:
            try:
                docs = filtered_retrieval(query, {}, k=5)
            except Exception:
                docs = []

        evidence_docs = context.get("evidence_docs", [])
        evidence_docs.extend(docs or [])

        stats = get_retrieval_statistics(evidence_docs)
        evidence_map = context.get("evidence_map", {})
        # normalize any prior list values to sets for safe mutation
        for k, v in list(evidence_map.items()):
            if isinstance(v, list):
                evidence_map[k] = set(v)
        for d in docs or []:
            meta = getattr(d, "metadata", {}) or {}
            dtype = meta.get("document_type", "unknown")
            source = meta.get("source") or meta.get("book_title") or meta.get("title") or "unknown"
            evidence_map.setdefault(dtype, set()).add(source)

        # convert sets to sorted lists for JSON compatibility
        evidence_map_serializable = {k: sorted(list(v)) for k, v in evidence_map.items()}

        return {
            "evidence_docs": evidence_docs,
            "evidence_summary": stats.get("document_types", {}),
            "evidence_map": evidence_map_serializable,
        }
