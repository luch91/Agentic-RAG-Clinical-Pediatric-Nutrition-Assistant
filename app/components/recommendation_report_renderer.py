"""
Recommendation Report Renderer

Produces a structured report from recommendation payloads.
"""

from __future__ import annotations

from datetime import datetime
from typing import Dict, Any, List, Optional


def render_recommendation_report(payload: Dict[str, Any], session: Dict[str, Any]) -> Dict[str, Any]:
    slots = session.get("slots", {}) if session else {}
    report = {
        "schema_version": "recommendation_report_v1",
        "generated_at": datetime.utcnow().isoformat(),
        "patient_summary": _build_patient_summary(slots),
        "bmi_info": payload.get("bmi_info"),
        "micronutrient_targets": payload.get("micronutrient_targets", {}),
        "food_sources": payload.get("food_sources", {}),
        "citations": payload.get("citations_summary") or payload.get("citations") or {},
        "compliance": payload.get("compliance") or {},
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
    }


def _micronutrient_rows(micros: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows = []
    for nutrient, details in (micros or {}).items():
        if not isinstance(details, dict):
            continue
        rows.append({
            "nutrient": nutrient,
            "display_value": details.get("display_value"),
            "unit": details.get("unit"),
            "source": details.get("source"),
            "citation": details.get("citation"),
        })
    return rows


def _build_ui_sections(report: Dict[str, Any]) -> List[Dict[str, Any]]:
    sections: List[Dict[str, Any]] = [
        {
            "id": "patient_summary",
            "title": "Patient Summary",
            "type": "key_value",
            "data": report.get("patient_summary", {}),
        },
        {
            "id": "bmi_info",
            "title": "BMI / Growth",
            "type": "key_value",
            "data": report.get("bmi_info") or {},
        },
        {
            "id": "micronutrient_targets",
            "title": "Micronutrient Targets",
            "type": "table",
            "columns": ["nutrient", "display_value", "unit", "source", "citation"],
            "rows": _micronutrient_rows(report.get("micronutrient_targets", {})),
        },
        {
            "id": "food_sources",
            "title": "Food Sources",
            "type": "mapping",
            "data": report.get("food_sources", {}),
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
    ]
    return sections
