"""
app.components - Core Components Package

All therapy flow components and managers for the Clinical Pediatric Nutrition RAG Chatbot.

Phases:
- Phase 1-2: Foundation and data layer
- Phase 3: Core components (classifiers, computation)
- Phase 4: Retrieval and food systems
- Phase 5: Therapy core (therapy generator)
- Phase 6: Meal planning
- Phase 7: Orchestration (LLM response manager)
"""

# Phase 2: Data Layer
from app.components.dri_loader import DRILoader
# from app.components.metadata_enricher import MetadataEnricher  # Module has functions, not a class

# Phase 3: Core Components
from app.components.query_classifier import NutritionQueryClassifier
from app.components.computation_manager import ComputationManager
from app.components.followup_question_generator import FollowUpQuestionGenerator

# Phase 4: Retrieval & Food Systems
from app.components.hybrid_retriever import (
    filtered_retrieval,
    retrieve_for_therapy_step,
    init_retriever
)
from app.components.fct_manager import FCTManager

# Phase 5: Therapy Core
from app.components.therapy_generator import TherapyGenerator

# Phase 6: Meal Planning
from app.components.meal_plan_generator import MealPlanGenerator

# Phase 7: Orchestration & Support
from app.components.llm_response_manager import LLMResponseManager
from app.components.citation_manager import CitationManager
from app.components.profile_summary_card import ProfileSummaryCard
from app.components.therapy_report_renderer import render_therapy_report
from app.components.recommendation_report_renderer import render_recommendation_report

# Vector Store (if available)
try:
    from app.components.vector_store import load_vector_store
except ImportError:
    load_vector_store = None

__all__ = [
    # Phase 2
    'DRILoader',
    # 'MetadataEnricher',  # Module has functions, not a class

    # Phase 3
    'NutritionQueryClassifier',
    'ComputationManager',
    'FollowUpQuestionGenerator',

    # Phase 4
    'filtered_retrieval',
    'retrieve_for_therapy_step',
    'init_retriever',
    'FCTManager',

    # Phase 5
    'TherapyGenerator',

    # Phase 6
    'MealPlanGenerator',

    # Phase 7
    'LLMResponseManager',
    'CitationManager',
    'ProfileSummaryCard',
    'render_therapy_report',
    'render_recommendation_report',

    # Vector Store
    'load_vector_store',
]
