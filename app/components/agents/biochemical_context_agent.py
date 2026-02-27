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


class BiochemicalContextAgent(Agent):
    name = "biochemical_context"

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        llm = context.get("llm")
        session = context.get("session", {})
        slots = session.get("slots", {})
        adjustments = context.get("therapeutic_adjustments")
        if not llm or not adjustments:
            return {}

        diagnosis = slots.get("diagnosis")
        if not diagnosis:
            return {}

        try:
            affected = list(adjustments.keys())
            bio = llm.therapy_gen.get_biochemical_context(
                diagnosis=diagnosis,
                affected_nutrients=affected,
            )
            return {"biochemical_context": bio}
        except Exception:
            return {}
