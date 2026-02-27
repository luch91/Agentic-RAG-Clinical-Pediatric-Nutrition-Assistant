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

from app.components.metadata_enricher import get_citation_metadata
from app.components.citation_manager import CitationManager


class CitationAgent(Agent):
    name = "citations"

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        docs = context.get("evidence_docs") or []
        if not docs:
            return {}

        citations = CitationManager()
        for d in docs:
            meta = get_citation_metadata(d)
            citations.add_citation(
                source=meta.get("source"),
                chapter=meta.get("chapter"),
                page=meta.get("page"),
                context=meta.get("context"),
                source_type=getattr(d, "metadata", {}).get("document_type"),
            )

        return {
            "citations_grouped": citations.get_grouped_citations(),
            "citations_summary": citations.get_summary(),
        }
