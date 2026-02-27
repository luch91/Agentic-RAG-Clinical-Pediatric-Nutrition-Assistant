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


class IntakeAgent(Agent):
    name = "intake"

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        session = context.get("session", {})
        slots = session.get("slots", {})
        intent = context.get("intent")
        llm = context.get("llm")
        query_info = context.get("query_info", {})
        consents = session.get("consents", {})

        missing = []
        if intent in {"therapy", "recommendation"}:
            if not slots.get("age"):
                missing.append("age")
            if not slots.get("sex"):
                missing.append("sex")
        if intent == "therapy":
            for k in ["diagnosis", "weight_kg", "height_cm"]:
                if not slots.get(k):
                    missing.append(k)
            meds_provided = slots.get("_medications_provided", False)
            if not meds_provided and slots.get("medications") is None:
                missing.append("medications")
            has_biomarkers = bool(slots.get("biomarkers_detailed")) or bool(slots.get("biomarkers")) or bool(session.get("lab_results"))
            if not has_biomarkers:
                missing.append("biomarkers")

        out = {"intake_missing": missing}

        # Consent enforcement for therapy handled here to avoid duplication
        if intent == "therapy" and llm:
            consent_state = consents.get("therapy")
            if consent_state is not True:
                session["awaiting_slot"] = "therapy_consent"
                session["last_followup_question"] = (
                    "This workflow provides clinical-grade therapeutic guidance and requires explicit consent. "
                    "Do you consent to proceed? Reply 'yes' or 'no'."
                )
                llm._set_state(session, "awaiting_therapy_consent")
                out["blocked_response"] = {"status": "needs_consent", "message": session["last_followup_question"]}
                return out

        # Strict intake enforcement: stop pipeline and ask a follow-up when required data is missing
        if missing and llm:
            followup = llm.followup_gen.generate_follow_up_question(
                query_info, session.get("slots"), session.get("lab_results"), session.get("clarifications")
            )
            if followup:
                session["awaiting_slot"] = followup.get("slot")
                session["last_followup_question"] = followup.get("question")
                llm._set_state(session, f"awaiting_{followup.get('slot')}")
                out["blocked_response"] = {"status": "needs_slot", "followup": followup}
        return out
