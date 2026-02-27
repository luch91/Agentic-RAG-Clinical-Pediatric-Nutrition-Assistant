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


class MealPlanAgent(Agent):
    name = "meal_plan"

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        llm = context.get("llm")
        session = context.get("session", {})
        slots = session.get("slots", {})
        adjustments = context.get("therapeutic_adjustments")
        if not llm or not adjustments:
            return {}

        if session.get("clarifications", {}).get("wants_meal_plan") is not True:
            return {}

        try:
            meal_plan = llm.meal_plan_gen.generate_3day_plan(
                therapeutic_requirements=adjustments,
                food_sources=context.get("food_sources", {}),
                diagnosis=slots.get("diagnosis", "Clinical Nutrition Therapy"),
                medications=slots.get("medications", []),
                country=slots.get("country", ""),
                allergies=slots.get("allergies", []),
            )
            return {"agent_meal_plan": meal_plan}
        except Exception:
            return {}
