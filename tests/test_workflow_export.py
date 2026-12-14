import json
from pathlib import Path


WORKFLOW = Path(__file__).parents[1] / "workflows/clanker-smoke-test.json"


def test_smoke_workflow_is_valid_json():
    workflow = json.loads(WORKFLOW.read_text(encoding="utf-8"))

    assert workflow["active"] is False
    assert workflow["name"] == "Clanker Smoke Test"


def test_smoke_workflow_has_manual_trigger_and_timestamp():
    workflow = json.loads(WORKFLOW.read_text(encoding="utf-8"))
    node_types = {node["type"] for node in workflow["nodes"]}
    node_names = {node["name"] for node in workflow["nodes"]}

    assert "n8n-nodes-base.manualTrigger" in node_types
    assert "n8n-nodes-base.code" in node_types
    assert "Set Result" in node_names
    assert "Add Timestamp" in node_names
