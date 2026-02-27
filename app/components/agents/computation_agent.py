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


class ComputationAgent(Agent):
    """Compute baseline nutrient targets (stored in context only)."""

    name = "compute"

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        llm = context.get("llm")
        session = context.get("session", {})
        slots = session.get("slots", {})
        if not llm:
            return {}

        age = slots.get("age")
        sex = (slots.get("sex") or "F")[0].upper()
        weight = slots.get("weight_kg")
        height = slots.get("height_cm")
        activity = slots.get("activity_level", "light")

        if not all([age, sex, weight, height]):
            return {}

        try:
            targets = llm.computation.estimate_energy_macros(int(age), sex, float(weight), float(height), activity)
            return {"baseline_targets": targets}
        except Exception:
            return {}
