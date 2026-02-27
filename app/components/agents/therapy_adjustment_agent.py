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


class TherapyAdjustmentAgent(Agent):
    name = "therapy_adjust"

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        llm = context.get("llm")
        session = context.get("session", {})
        slots = session.get("slots", {})
        baseline = context.get("baseline_dri")
        if not llm or not baseline:
            return {}

        diagnosis = slots.get("diagnosis")
        age = slots.get("age")
        weight = slots.get("weight_kg")
        if not all([diagnosis, age, weight]):
            return {}

        try:
            adjustments = llm.therapy_gen.get_therapeutic_adjustments(
                diagnosis=diagnosis,
                baseline_dri=baseline,
                age=int(age),
                weight=float(weight),
            )
            return {"therapeutic_adjustments": adjustments}
        except Exception:
            return {}
