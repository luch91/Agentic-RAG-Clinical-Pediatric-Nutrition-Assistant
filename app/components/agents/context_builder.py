from typing import Dict, Any, List


def build_context_summary(session: Dict[str, Any]) -> Dict[str, Any]:
    slots = session.get("slots", {})
    missing = []
    for key in ["age", "sex", "weight_kg", "height_cm", "diagnosis", "country", "medications", "biomarkers"]:
        if not slots.get(key):
            missing.append(key)
    summary = {
        "facts": {
            "age": slots.get("age"),
            "sex": slots.get("sex"),
            "weight_kg": slots.get("weight_kg"),
            "height_cm": slots.get("height_cm"),
            "diagnosis": slots.get("diagnosis"),
            "country": slots.get("country"),
        },
        "open_questions": missing,
        "last_state": session.get("state"),
    }
    return summary
