from typing import Dict, Any, List
import importlib.util
from pathlib import Path

try:
    from app.components.agents.agent_registry import get_agent
    from app.components.agents.evidence_checker import check_coverage
    from app.components.agents.context_builder import build_context_summary
except Exception:
    base_path = Path(__file__).resolve().parent
    registry_spec = importlib.util.spec_from_file_location("agent_registry", base_path / "agent_registry.py")
    registry_module = importlib.util.module_from_spec(registry_spec)
    registry_spec.loader.exec_module(registry_module)
    get_agent = registry_module.get_agent

    checker_spec = importlib.util.spec_from_file_location("evidence_checker", base_path / "evidence_checker.py")
    checker_module = importlib.util.module_from_spec(checker_spec)
    checker_spec.loader.exec_module(checker_module)
    check_coverage = checker_module.check_coverage

    context_spec = importlib.util.spec_from_file_location("context_builder", base_path / "context_builder.py")
    context_module = importlib.util.module_from_spec(context_spec)
    context_spec.loader.exec_module(context_module)
    build_context_summary = context_module.build_context_summary


class Supervisor:
    """Execute a named agent pipeline against a shared context."""

    def run_pipeline(self, pipeline: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        if "session" in context:
            context["context_summary"] = build_context_summary(context["session"])
        for name in pipeline:
            agent = get_agent(name)
            out = agent.run(context)
            if out:
                context.update(out)
            # Diagnostics (no behavior impact)
            context.setdefault("agent_trace", []).append(name)
            if context.get("blocked_response"):
                return context
        # Attach evidence coverage if present in context
        evidence_summary = context.get("evidence_summary")
        intent = context.get("intent")
        if evidence_summary and intent:
            context["evidence_coverage"] = check_coverage(intent, evidence_summary)
        return context
