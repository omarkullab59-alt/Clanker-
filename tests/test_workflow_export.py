import json
from pathlib import Path

WORKFLOW = Path(__file__).parents[1] / "workflows/clanker-smoke-test.json"
WEEKLY_TEMPLATE = Path(__file__).parents[1] / "workflows/weekly-update-template.json"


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


def test_smoke_workflow_is_offline_and_connected():
    workflow = json.loads(WORKFLOW.read_text(encoding="utf-8"))
    node_types = {node["type"] for node in workflow["nodes"]}
    node_parameters = "\n".join(
        json.dumps(node.get("parameters", {}))
        for node in workflow["nodes"]
    )

    assert "n8n-nodes-base.httpRequest" not in node_types
    assert "credentials" not in workflow
    assert "https://" not in node_parameters
    assert "http://" not in node_parameters
    assert workflow["connections"]["Manual Trigger"]["main"][0][0]["node"] == "Set Result"
    assert workflow["connections"]["Set Result"]["main"][0][0]["node"] == "Add Timestamp"


def test_weekly_template_is_inactive_manual_workflow():
    workflow = json.loads(WEEKLY_TEMPLATE.read_text(encoding="utf-8"))
    node_types = {node["type"] for node in workflow["nodes"]}
    node_names = {node["name"] for node in workflow["nodes"]}

    assert workflow["active"] is False
    assert "n8n-nodes-base.manualTrigger" in node_types
    assert {"Neue Dateien", "Zusammenfassen", "Karten"} <= node_names


def test_weekly_template_connects_placeholder_steps_in_order():
    workflow = json.loads(WEEKLY_TEMPLATE.read_text(encoding="utf-8"))
    connections = workflow["connections"]

    assert connections["Manuell starten"]["main"][0][0]["node"] == "Neue Dateien"
    assert connections["Neue Dateien"]["main"][0][0]["node"] == "Zusammenfassen"
    assert connections["Zusammenfassen"]["main"][0][0]["node"] == "Karten"
