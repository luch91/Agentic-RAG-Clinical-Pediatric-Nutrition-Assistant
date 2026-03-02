import importlib.util
from pathlib import Path


def _load_followup_generator_class():
    module_path = Path(__file__).resolve().parents[1] / "app" / "components" / "followup_question_generator.py"
    spec = importlib.util.spec_from_file_location("followup_question_generator", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.FollowUpQuestionGenerator


def _load_pipeline_router():
    module_path = Path(__file__).resolve().parents[1] / "app" / "components" / "agents" / "pipeline_router.py"
    spec = importlib.util.spec_from_file_location("pipeline_router", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_followup_generator_basic_questions():
    FollowUpQuestionGenerator = _load_followup_generator_class()
    gen = FollowUpQuestionGenerator()
    assert "age" in gen._create_question_for_slot("age").lower()
    assert "sex" in gen._create_question_for_slot("sex").lower()
    assert "medications" in gen._create_question_for_slot("medications").lower()


def test_pipeline_router_has_all_intents():
    router = _load_pipeline_router()
    assert router.get_pipeline("therapy")
    assert router.get_pipeline("recommendation")
    assert router.get_pipeline("comparison")
    assert router.get_pipeline("general")


def test_agent_registry_has_response_agent():
    module_path = Path(__file__).resolve().parents[1] / "app" / "components" / "agents" / "agent_registry.py"
    spec = importlib.util.spec_from_file_location("agent_registry", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert "response" in module.AGENTS


def test_context_builder_summary():
    module_path = Path(__file__).resolve().parents[1] / "app" / "components" / "agents" / "context_builder.py"
    spec = importlib.util.spec_from_file_location("context_builder", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    summary = module.build_context_summary({"slots": {"age": 5, "sex": "F"}, "state": "therapy"})
    assert summary["facts"]["age"] == 5
    assert "diagnosis" in summary["open_questions"]


def test_supervisor_records_trace():
    module_path = Path(__file__).resolve().parents[1] / "app" / "components" / "agents" / "supervisor.py"
    spec = importlib.util.spec_from_file_location("supervisor", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    class DummyAgent:
        def run(self, context):
            return {"ok": True}

    # Patch get_agent locally
    module.get_agent = lambda name: DummyAgent()
    sup = module.Supervisor()
    out = sup.run_pipeline(["a", "b"], {"session": {"slots": {}}})
    assert out.get("agent_trace") == ["a", "b"]


def test_recommendation_response_no_baseline_ok():
    module_path = Path(__file__).resolve().parents[1] / "app" / "components" / "agents" / "recommendation_response_agent.py"
    spec = importlib.util.spec_from_file_location("recommendation_response_agent", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    agent = module.RecommendationResponseAgent()
    context = {
        "llm": type("X", (), {"compute_bmi_or_wfl": lambda *a, **k: {}, "computation": type("Y", (), {"get_micronutrient_targets": lambda *a, **k: {}})(), "_build_compliance_block": lambda *a, **k: {}})(),
        "session": {"slots": {"age": 5, "sex": "F"}},
        "session_id": "s",
        "query": "test",
        "query_info": {},
    }
    out = agent.run(context)
    assert out.get("response", {}).get("status") == "ok"
    payload = out.get("response", {}).get("payload", {})
    assert payload.get("report", {}).get("schema_version") == "recommendation_report_v1"


def test_general_response_agent_snippets():
    module_path = Path(__file__).resolve().parents[1] / "app" / "components" / "agents" / "general_response_agent.py"
    spec = importlib.util.spec_from_file_location("general_response_agent", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    agent = module.GeneralResponseAgent()
    dummy_doc = type("D", (), {"page_content": "abc", "metadata": {"title": "T", "source": "S"}})()
    context = {
        "llm": type("X", (), {"_handle_general": lambda *a, **k: {"status": "ok", "payload": {}}})(),
        "session": {"slots": {}},
        "session_id": "s",
        "query": "q",
        "query_info": {},
        "evidence_docs": [dummy_doc],
    }
    out = agent.run(context)
    assert out.get("response", {}).get("status") == "ok"


def test_therapy_report_renderer_basic():
    module_path = Path(__file__).resolve().parents[1] / "app" / "components" / "therapy_report_renderer.py"
    spec = importlib.util.spec_from_file_location("therapy_report_renderer", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    payload = {
        "baseline_dri": {"protein": {"value": 45, "unit": "g", "source": "DRI", "citation": "DRI", "type": "eq"}},
        "therapeutic_adjustments": {"protein": {"baseline": 45, "adjusted": 50, "unit": "g", "reason": "test", "source": "CPD"}},
        "citations_summary": {"step2_adjustments": ["CPD"]},
        "compliance": {"status": "ok"},
    }
    session = {"slots": {"age": 5, "sex": "F", "diagnosis": "Test"}}
    report = module.render_therapy_report(payload, session, {})
    assert report["patient_summary"]["age"] == 5
    assert report["baseline_dri_table"][0]["nutrient"] == "protein"
    assert report["adjustment_table"][0]["adjusted"] == 50
    assert report["schema_version"] == "therapy_report_v1"
    assert report["sections"][0]["id"] == "patient_summary"


def test_pediatric_gate_blocks_adult():
    module_path = Path(__file__).resolve().parents[1] / "app" / "components" / "llm_response_manager.py"
    spec = importlib.util.spec_from_file_location("llm_response_manager", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    mgr = module.LLMResponseManager.__new__(module.LLMResponseManager)
    # minimal stubs to satisfy _pediatric_gate
    mgr.default_session_id = "default"
    mgr._set_state = lambda *a, **k: None
    mgr._build_compliance_block = lambda *a, **k: {}
    mgr._handle_general = lambda *a, **k: {"status": "ok", "payload": {}}
    mgr._get_session = lambda sid: {"slots": {}}
    session = {"slots": {"age": 30}}
    out = module.LLMResponseManager._pediatric_gate(mgr, session, "therapy")
    assert out and out.get("status") == "out_of_scope"
