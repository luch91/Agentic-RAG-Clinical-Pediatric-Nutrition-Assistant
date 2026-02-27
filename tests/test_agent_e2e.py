import importlib.util
from pathlib import Path


def _load_supervisor_module():
    module_path = Path(__file__).resolve().parents[1] / "app" / "components" / "agents" / "supervisor.py"
    spec = importlib.util.spec_from_file_location("supervisor", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_supervisor_blocks_on_intake():
    module = _load_supervisor_module()

    class IntakeBlocker:
        def run(self, context):
            return {"blocked_response": {"status": "needs_slot", "followup": {"slot": "age"}}}

    module.get_agent = lambda name: IntakeBlocker()
    sup = module.Supervisor()
    out = sup.run_pipeline(["intake", "retrieval"], {"session": {"slots": {}}})
    assert out.get("blocked_response", {}).get("status") == "needs_slot"
    assert out.get("agent_trace") == ["intake"]


def test_supervisor_evidence_coverage():
    module = _load_supervisor_module()

    class EvidenceAgent:
        def run(self, context):
            return {"evidence_summary": {"dri": 1, "fct": 1}}

    class ResponseAgent:
        def run(self, context):
            return {"response": {"status": "ok", "payload": {}}}

    def get_agent(name):
        return EvidenceAgent() if name == "retrieval" else ResponseAgent()

    module.get_agent = get_agent
    sup = module.Supervisor()
    out = sup.run_pipeline(["retrieval", "response"], {"session": {"slots": {}}, "intent": "recommendation"})
    assert out.get("evidence_coverage", {}).get("missing") == []
