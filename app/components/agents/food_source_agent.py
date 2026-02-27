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


class FoodSourceAgent(Agent):
    name = "food_sources"

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        llm = context.get("llm")
        session = context.get("session", {})
        slots = session.get("slots", {})
        adjustments = context.get("therapeutic_adjustments")
        if not llm or not adjustments:
            return {}

        try:
            food_sources = llm.fct_mgr.get_food_sources_for_requirements(
                therapeutic_requirements=adjustments,
                country=slots.get("country", "Kenya"),
                diagnosis=slots.get("diagnosis"),
                allergies=slots.get("allergies", []),
                k=5,
            )
            return {"food_sources": food_sources}
        except Exception:
            return {}
