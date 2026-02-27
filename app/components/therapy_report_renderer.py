"""
Therapy Report Renderer

Produces a clinician-friendly, structured report from therapy pipeline payloads.
The renderer does not compute clinical values; it only formats existing outputs.
"""

from __future__ import annotations

from datetime import datetime
from typing import Dict, Any, List, Optional


def render_therapy_report(payload: Dict[str, Any], session: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Build a structured therapy report.

    Args:
        payload: Therapy response payload (baseline, adjustments, sources, etc.)
        session: Session object (slots, consents, state)
        context: Optional shared context from pipeline

    Returns:
        Dict report with consistent sections suitable for UI or export.
    """
    slots = session.get("slots", {}) if session else {}
    context = context or {}

    report = {
        "schema_version": "therapy_report_v1",
        "generated_at": datetime.utcnow().isoformat(),
        "patient_summary": _build_patient_summary(slots),
        "baseline_dri_table": _build_baseline_table(payload.get("baseline_dri", {})),
        "adjustment_table": _build_adjustment_table(payload.get("therapeutic_adjustments", {})),
        "biochemical_context": payload.get("biochemical_context"),
        "drug_interactions": payload.get("drug_nutrient_interactions", []) or [],
        "food_sources": payload.get("food_sources", {}) or {},
        "meal_plan_summary": _summarize_meal_plan(payload.get("meal_plan")),
        "citations": payload.get("citations_summary") or payload.get("citations") or {},
        "compliance": payload.get("compliance") or {},
        "evidence_coverage": context.get("evidence_coverage") or payload.get("evidence_coverage"),
        "notes": _build_notes(payload, session),
        "sections": [],
    }

    report["sections"] = _build_ui_sections(report)
    return report


def _build_patient_summary(slots: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "name": slots.get("name"),
        "age": slots.get("age"),
        "sex": slots.get("sex"),
        "weight_kg": slots.get("weight_kg"),
        "height_cm": slots.get("height_cm"),
        "diagnosis": slots.get("diagnosis"),
        "therapy_area": slots.get("therapy_area"),
        "medications": slots.get("medications", []),
        "allergies": slots.get("allergies", []),
        "country": slots.get("country"),
        "biomarkers": slots.get("biomarkers_detailed") or slots.get("biomarkers") or {},
    }


def _build_baseline_table(baseline: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for nutrient, details in (baseline or {}).items():
        if not isinstance(details, dict):
            continue
        rows.append({
            "nutrient": nutrient,
            "value": details.get("value"),
            "unit": details.get("unit"),
            "source": details.get("source"),
            "citation": details.get("citation"),
            "type": details.get("type"),
        })
    return rows


def _build_adjustment_table(adjustments: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for nutrient, details in (adjustments or {}).items():
        if not isinstance(details, dict):
            continue
        baseline = details.get("baseline")
        adjusted = details.get("adjusted")
        delta = None
        if baseline is not None and adjusted is not None:
            try:
                delta = float(adjusted) - float(baseline)
            except Exception:
                delta = None
        rows.append({
            "nutrient": nutrient,
            "baseline": baseline,
            "adjusted": adjusted,
            "delta": delta,
            "unit": details.get("unit"),
            "reason": details.get("reason"),
            "source": details.get("source"),
            "adjustment_type": details.get("adjustment_type"),
        })
    return rows


def _summarize_meal_plan(meal_plan: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not meal_plan or not isinstance(meal_plan, dict):
        return None
    summary = meal_plan.get("summary") or {}
    return {
        "total_meals": summary.get("total_meals"),
        "average_compliance": summary.get("average_compliance"),
        "status": summary.get("status"),
        "medication_notes": meal_plan.get("medication_notes", []),
    }


def _build_notes(payload: Dict[str, Any], session: Dict[str, Any]) -> List[str]:
    notes: List[str] = []
    if session:
        consents = session.get("consents", {})
        if consents.get("therapy") is not True:
            notes.append("Therapy consent not confirmed in session.")
    if not payload.get("citations") and not payload.get("citations_summary"):
        notes.append("No citations attached to this response.")
    return notes


def _build_ui_sections(report: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Create UI-friendly ordered sections from the report."""
    return [
        {
            "id": "patient_summary",
            "title": "Patient Summary",
            "type": "key_value",
            "data": report.get("patient_summary", {}),
        },
        {
            "id": "baseline_dri",
            "title": "Baseline DRI Targets",
            "type": "table",
            "columns": ["nutrient", "value", "unit", "source", "citation", "type"],
            "rows": report.get("baseline_dri_table", []),
        },
        {
            "id": "adjustments",
            "title": "Therapeutic Adjustments",
            "type": "table",
            "columns": ["nutrient", "baseline", "adjusted", "delta", "unit", "reason", "source", "adjustment_type"],
            "rows": report.get("adjustment_table", []),
        },
        {
            "id": "biochemical_context",
            "title": "Biochemical Context",
            "type": "text_or_object",
            "data": report.get("biochemical_context"),
        },
        {
            "id": "drug_interactions",
            "title": "Drug-Nutrient Interactions",
            "type": "list",
            "items": report.get("drug_interactions", []),
        },
        {
            "id": "food_sources",
            "title": "Food Sources",
            "type": "mapping",
            "data": report.get("food_sources", {}),
        },
        {
            "id": "meal_plan_summary",
            "title": "Meal Plan Summary",
            "type": "key_value",
            "data": report.get("meal_plan_summary"),
        },
        {
            "id": "citations",
            "title": "Citations",
            "type": "mapping",
            "data": report.get("citations", {}),
        },
        {
            "id": "compliance",
            "title": "Compliance",
            "type": "key_value",
            "data": report.get("compliance", {}),
        },
        {
            "id": "notes",
            "title": "Notes",
            "type": "list",
            "items": report.get("notes", []),
        },
    ]
