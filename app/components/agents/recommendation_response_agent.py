from typing import Dict, Any
import importlib.util
from pathlib import Path

try:
    from .base import Agent
    from app.components.recommendation_report_renderer import render_recommendation_report
except Exception:
    base_path = Path(__file__).resolve().parent
    base_spec = importlib.util.spec_from_file_location("agents_base", base_path / "base.py")
    base_module = importlib.util.module_from_spec(base_spec)
    base_spec.loader.exec_module(base_module)
    Agent = base_module.Agent
    renderer_spec = importlib.util.spec_from_file_location("recommendation_report_renderer", base_path.parent / "recommendation_report_renderer.py")
    renderer_module = importlib.util.module_from_spec(renderer_spec)
    renderer_spec.loader.exec_module(renderer_module)
    render_recommendation_report = renderer_module.render_recommendation_report


class RecommendationResponseAgent(Agent):
    name = "recommendation_response"

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        llm = context.get("llm")
        session = context.get("session", {})
        slots = session.get("slots", {})
        if not llm:
            return {}

        baseline = context.get("baseline_targets")
        age = slots.get("age")
        sex = (slots.get("sex") or "F")[0].upper()
        if not baseline and all([age, sex]):
            # proceed without baseline_targets; we can still compute BMI and micronutrients
            baseline = {}

        payload = {
            "query_type": "recommendation",
            "bmi_info": llm.compute_bmi_or_wfl(
                float(slots.get("age")) if slots.get("age") is not None else None,
                slots.get("weight_kg"),
                slots.get("height_cm"),
                is_preterm=slots.get("is_preterm", False),
            ),
            "micronutrient_targets": llm.computation.get_micronutrient_targets(
                int(slots.get("age")) if slots.get("age") is not None else 0,
                (slots.get("sex") or "F")[0].upper(),
            ),
            "food_sources": context.get("food_sources") or {},
            "summary_text": "Provided DRI-based nutrient targets and representative food sources. This is NOT a therapeutic diet.",
            "compliance": llm._build_compliance_block(session, "recommendation"),
        }

        payload["report"] = render_recommendation_report(payload, session)
        return {"response": {"status": "ok", "payload": payload}}
