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


class DrugInteractionAgent(Agent):
    name = "drug_interactions"

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        llm = context.get("llm")
        session = context.get("session", {})
        slots = session.get("slots", {})
        adjustments = context.get("therapeutic_adjustments")
        if not llm or not adjustments:
            return {}

        meds = slots.get("medications") or []
        if meds is None:
            meds = []

        try:
            interactions = llm.therapy_gen.calculate_drug_nutrient_interactions(
                medications=meds,
                adjusted_requirements=adjustments,
            )
            return {"drug_interactions": interactions}
        except Exception:
            return {}
