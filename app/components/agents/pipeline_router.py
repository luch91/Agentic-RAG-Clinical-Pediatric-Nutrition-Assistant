"""
Intent-to-pipeline routing for multi-agent orchestration.
Pipelines are executed by the supervisor, with legacy fallback inside response agents.
"""

from typing import List


PIPELINES = {
    "therapy": [
        "intake",
        "retrieval_dri",
        "baseline_dri",
        "retrieval_adjust",
        "therapy_adjust",
        "biochemical_context",
        "retrieval_drug",
        "drug_interactions",
        "retrieval_fct",
        "food_sources",
        "meal_plan",
        "citations",
        "therapy_response",
    ],
    "recommendation": ["intake", "retrieval_dri", "compute", "retrieval_fct", "food_sources", "citations", "recommendation_response"],
    "comparison": ["intake", "retrieval_compare", "citations", "comparison_response"],
    "general": ["retrieval_general", "citations", "general_response"],
}


def get_pipeline(intent: str) -> List[str]:
    return PIPELINES.get(intent, PIPELINES["general"])
