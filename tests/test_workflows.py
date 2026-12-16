import base64
import json
import re
from pathlib import Path

import pytest

WORKFLOWS = Path(__file__).parents[1] / "workflows"
FORBIDDEN_MARKERS = (
    "ilias",
    "api_key",
    "api-key",
    "access_token",
    "refresh_token",
    "client_secret",
    "authorization",
    "bearer ",
    "password",
    "secret",
    "token",
)
PRIVATE_ID_PATTERNS = (
    re.compile(r"\b[A-Z]{2,6}[-_]\d{3,8}\b"),
    re.compile(r"\b(?:course|kurs)[-_ ]?(?:id)?\s*[:=]\s*['\"]?\d{3,}\b", re.IGNORECASE),
)


def contains_private_markers(serialized_workflow: str) -> bool:
    normalized = serialized_workflow.casefold()
    return any(marker in normalized for marker in FORBIDDEN_MARKERS) or any(
        pattern.search(serialized_workflow) for pattern in PRIVATE_ID_PATTERNS
    )


def test_every_workflow_is_valid_inactive_and_has_a_trigger():
    paths = sorted(WORKFLOWS.glob("*.json"))
    assert paths, "Expected at least one exported workflow"

    for path in paths:
        workflow = json.loads(path.read_text(encoding="utf-8"))
        nodes = workflow["nodes"]
        node_names = {node["name"] for node in nodes}

        assert workflow["active"] is False, path.name
        assert any(node["type"].endswith("Trigger") for node in nodes), path.name
        assert not contains_private_markers(
            json.dumps(workflow, ensure_ascii=False)
        ), path.name

        for source, connections in workflow["connections"].items():
            assert source in node_names, path.name
            for output in connections.get("main", []):
                for connection in output:
                    assert connection["node"] in node_names, path.name


@pytest.mark.parametrize(
    "example",
    (
        "ILIAS",
        "api_key: example",
        "access_token: example",
        "token: example",
        "ABC-12345",
        "course_id: 12345",
    ),
)
def test_private_content_guard_detects_sensitive_examples(example):
    assert contains_private_markers(example)


def test_document_to_flashcards_uses_local_upload_and_configurable_file():
    workflow = json.loads(
        (WORKFLOWS / "clanker-doc-to-flashcards.json").read_text(encoding="utf-8")
    )
    nodes = {node["name"]: node for node in workflow["nodes"]}
    node_types = {node["type"] for node in workflow["nodes"]}
    settings = nodes["Workflow Settings"]["parameters"]["assignments"]["assignments"]
    settings_by_name = {item["name"]: item["value"] for item in settings}
    request = nodes["Upload to Clanker"]["parameters"]

    assert {"n8n-nodes-base.manualTrigger", "n8n-nodes-base.scheduleTrigger"} <= node_types
    assert request["url"] == "http://127.0.0.1:18790/api/upload"
    assert request["method"] == "POST"
    assert settings_by_name["outputPath"] == "{{OUTPUT_DIR}}/clanker-cards.tsv"
    example_text = base64.b64decode(settings_by_name["content_base64"]).decode("utf-8")
    assert "Flüssigkeit" in example_text
    assert "n8n-nodes-base.readWriteFile" in node_types
    assert "cards_tsv" in nodes["Validate and Prepare TSV"]["parameters"]["jsCode"]
