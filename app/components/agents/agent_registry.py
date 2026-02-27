"""
Phase A registry scaffolding for multi-agent orchestration.
No agents are executed yet; this is a placeholder for later phases.
"""

from typing import Dict
import importlib.util
from pathlib import Path

try:
    from .base import Agent
    from .legacy_response_agent import LegacyResponseAgent
    from .retrieval_agent import RetrievalAgent
    from .computation_agent import ComputationAgent
    from .therapy_adjustment_agent import TherapyAdjustmentAgent
    from .drug_interaction_agent import DrugInteractionAgent
    from .meal_plan_agent import MealPlanAgent
    from .intake_agent import IntakeAgent
    from .baseline_dri_agent import BaselineDRIAgent
    from .food_source_agent import FoodSourceAgent
    from .therapy_response_agent import TherapyResponseAgent
    from .recommendation_response_agent import RecommendationResponseAgent
    from .comparison_response_agent import ComparisonResponseAgent
    from .general_response_agent import GeneralResponseAgent
    from .biochemical_context_agent import BiochemicalContextAgent
    from .citation_agent import CitationAgent
except Exception:
    # Fallback for direct file import (tests) without package context
    base_path = Path(__file__).resolve().parent
    base_spec = importlib.util.spec_from_file_location("agents_base", base_path / "base.py")
    base_module = importlib.util.module_from_spec(base_spec)
    base_spec.loader.exec_module(base_module)
    Agent = base_module.Agent

    legacy_spec = importlib.util.spec_from_file_location("agents_legacy_response", base_path / "legacy_response_agent.py")
    legacy_module = importlib.util.module_from_spec(legacy_spec)
    legacy_spec.loader.exec_module(legacy_module)
    LegacyResponseAgent = legacy_module.LegacyResponseAgent

    retrieval_spec = importlib.util.spec_from_file_location("agents_retrieval", base_path / "retrieval_agent.py")
    retrieval_module = importlib.util.module_from_spec(retrieval_spec)
    retrieval_spec.loader.exec_module(retrieval_module)
    RetrievalAgent = retrieval_module.RetrievalAgent

    compute_spec = importlib.util.spec_from_file_location("agents_computation", base_path / "computation_agent.py")
    compute_module = importlib.util.module_from_spec(compute_spec)
    compute_spec.loader.exec_module(compute_module)
    ComputationAgent = compute_module.ComputationAgent

    therapy_spec = importlib.util.spec_from_file_location("agents_therapy_adjust", base_path / "therapy_adjustment_agent.py")
    therapy_module = importlib.util.module_from_spec(therapy_spec)
    therapy_spec.loader.exec_module(therapy_module)
    TherapyAdjustmentAgent = therapy_module.TherapyAdjustmentAgent

    drug_spec = importlib.util.spec_from_file_location("agents_drug_interactions", base_path / "drug_interaction_agent.py")
    drug_module = importlib.util.module_from_spec(drug_spec)
    drug_spec.loader.exec_module(drug_module)
    DrugInteractionAgent = drug_module.DrugInteractionAgent

    meal_spec = importlib.util.spec_from_file_location("agents_meal_plan", base_path / "meal_plan_agent.py")
    meal_module = importlib.util.module_from_spec(meal_spec)
    meal_spec.loader.exec_module(meal_module)
    MealPlanAgent = meal_module.MealPlanAgent

    intake_spec = importlib.util.spec_from_file_location("agents_intake", base_path / "intake_agent.py")
    intake_module = importlib.util.module_from_spec(intake_spec)
    intake_spec.loader.exec_module(intake_module)
    IntakeAgent = intake_module.IntakeAgent

    baseline_spec = importlib.util.spec_from_file_location("agents_baseline_dri", base_path / "baseline_dri_agent.py")
    baseline_module = importlib.util.module_from_spec(baseline_spec)
    baseline_spec.loader.exec_module(baseline_module)
    BaselineDRIAgent = baseline_module.BaselineDRIAgent

    food_spec = importlib.util.spec_from_file_location("agents_food_sources", base_path / "food_source_agent.py")
    food_module = importlib.util.module_from_spec(food_spec)
    food_spec.loader.exec_module(food_module)
    FoodSourceAgent = food_module.FoodSourceAgent

    therapy_resp_spec = importlib.util.spec_from_file_location("agents_therapy_response", base_path / "therapy_response_agent.py")
    therapy_resp_module = importlib.util.module_from_spec(therapy_resp_spec)
    therapy_resp_spec.loader.exec_module(therapy_resp_module)
    TherapyResponseAgent = therapy_resp_module.TherapyResponseAgent

    rec_resp_spec = importlib.util.spec_from_file_location("agents_recommendation_response", base_path / "recommendation_response_agent.py")
    rec_resp_module = importlib.util.module_from_spec(rec_resp_spec)
    rec_resp_spec.loader.exec_module(rec_resp_module)
    RecommendationResponseAgent = rec_resp_module.RecommendationResponseAgent

    comp_resp_spec = importlib.util.spec_from_file_location("agents_comparison_response", base_path / "comparison_response_agent.py")
    comp_resp_module = importlib.util.module_from_spec(comp_resp_spec)
    comp_resp_spec.loader.exec_module(comp_resp_module)
    ComparisonResponseAgent = comp_resp_module.ComparisonResponseAgent

    gen_resp_spec = importlib.util.spec_from_file_location("agents_general_response", base_path / "general_response_agent.py")
    gen_resp_module = importlib.util.module_from_spec(gen_resp_spec)
    gen_resp_spec.loader.exec_module(gen_resp_module)
    GeneralResponseAgent = gen_resp_module.GeneralResponseAgent

    bio_spec = importlib.util.spec_from_file_location("agents_biochemical_context", base_path / "biochemical_context_agent.py")
    bio_module = importlib.util.module_from_spec(bio_spec)
    bio_spec.loader.exec_module(bio_module)
    BiochemicalContextAgent = bio_module.BiochemicalContextAgent

    citation_spec = importlib.util.spec_from_file_location("agents_citation", base_path / "citation_agent.py")
    citation_module = importlib.util.module_from_spec(citation_spec)
    citation_spec.loader.exec_module(citation_module)
    CitationAgent = citation_module.CitationAgent


class NoOpAgent(Agent):
    name = "noop"

    def run(self, context):
        return {}


AGENTS: Dict[str, Agent] = {
    "noop": NoOpAgent(),
    "intake": IntakeAgent(),
    "retrieval_dri": RetrievalAgent("retrieval_dri", intent="therapy", step="step1_baseline"),
    "baseline_dri": BaselineDRIAgent(),
    "compute": ComputationAgent(),
    "retrieval_adjust": RetrievalAgent("retrieval_adjust", intent="therapy", step="step2_adjustments"),
    "therapy_adjust": TherapyAdjustmentAgent(),
    "biochemical_context": BiochemicalContextAgent(),
    "citations": CitationAgent(),
    "retrieval_drug": RetrievalAgent("retrieval_drug", intent="therapy", step="step4_drug_nutrient"),
    "drug_interactions": DrugInteractionAgent(),
    "retrieval_fct": RetrievalAgent("retrieval_fct", intent="therapy", step="step5_food_sources"),
    "food_sources": FoodSourceAgent(),
    "meal_plan": MealPlanAgent(),
    "retrieval_compare": RetrievalAgent("retrieval_compare", intent="comparison", step="primary"),
    "retrieval_general": RetrievalAgent("retrieval_general", intent="general", step="primary"),
    "response": LegacyResponseAgent(),
    "therapy_response": TherapyResponseAgent(),
    "recommendation_response": RecommendationResponseAgent(),
    "comparison_response": ComparisonResponseAgent(),
    "general_response": GeneralResponseAgent(),
}


def get_agent(name: str) -> Agent:
    return AGENTS[name]
