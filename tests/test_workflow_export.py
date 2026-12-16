import json
from pathlib import Path

WORKFLOWS = Path(__file__).parents[1] / "workflows"


def _load_workflow(name: str) -> dict:
    return json.loads((WORKFLOWS / name).read_text(encoding="utf-8"))


def test_smoke_workflow_checks_the_local_cockpit():
    workflow = _load_workflow("clanker-smoke-test.json")
    node_types = {node["type"] for node in workflow["nodes"]}

    assert workflow["active"] is False
    assert "n8n-nodes-base.manualTrigger" in node_types
    assert "n8n-nodes-base.httpRequest" in node_types
    request = next(
        node for node in workflow["nodes"] if node["type"] == "n8n-nodes-base.httpRequest"
    )
    assert request["parameters"]["url"] == "http://127.0.0.1:18790/api/status"
    assert workflow["connections"]["Manual Trigger"]["main"][0][0]["node"] == (
        "Check Clanker Cockpit"
    )


def test_weekly_template_uploads_and_checks_a_neutral_example():
    workflow = _load_workflow("weekly-update-template.json")
    node_types = {node["type"] for node in workflow["nodes"]}

    assert workflow["active"] is False
    assert "n8n-nodes-base.manualTrigger" in node_types
    assert "n8n-nodes-base.scheduleTrigger" in node_types
    assert "n8n-nodes-base.httpRequest" in node_types
    assert workflow["connections"]["Neutrales Beispieldokument"]["main"][0][0]["node"] == (
        "Dokument an Clanker senden"
    )
    assert workflow["connections"]["Dokument an Clanker senden"]["main"][0][0]["node"] == (
        "Zusammenfassung und Karten prüfen"
    )
