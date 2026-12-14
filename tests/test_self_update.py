import json
from pathlib import Path

import pytest

from scripts.model_watch import build_proposal, read_json_models
from scripts.update_guard import evaluate_payload, evaluate_update


def test_dependabot_is_bounded_to_weekly_github_actions():
    config = Path(".github/dependabot.yml").read_text(encoding="utf-8")

    assert 'package-ecosystem: "github-actions"' in config
    assert 'interval: "weekly"' in config
    assert "open-pull-requests-limit: 5" in config


def test_model_watch_only_proposes_new_free_candidates():
    result = build_proposal(
        current_models=["gemini-free", "groq-free", "existing-free"],
        discovered_models=[
            "new-free-model",
            "existing-free",
            "paid-model",
            "groq-free",
        ],
    )

    assert result["network_actions"] == 0
    assert result["change_applied"] is False
    assert result["approval_required"] is True
    assert result["candidates"] == ["new-free-model"]


def test_model_watch_deduplicates_candidates(tmp_path):
    fixture = tmp_path / "models.json"
    fixture.write_text(
        json.dumps(["demo-free", "demo-free", "paid-model"]),
        encoding="utf-8",
    )

    assert read_json_models(fixture) == ["demo-free", "demo-free", "paid-model"]
    result = build_proposal([], read_json_models(fixture))
    assert result["candidates"] == ["demo-free"]


def test_model_watch_rejects_non_list_fixture(tmp_path):
    fixture = tmp_path / "models.json"
    fixture.write_text(json.dumps({"model": "demo-free"}), encoding="utf-8")

    with pytest.raises(ValueError, match="JSON-Liste"):
        read_json_models(fixture)


def test_update_guard_requires_all_gates():
    result = evaluate_update(
        branch="feature",
        ci_status="passed",
        backup_created=True,
        confirmation="approved",
    )
    assert result["status"] == "blocked"
    assert result["executed"] is False
    assert result["deploy_allowed"] is False


def test_update_guard_ready_only_for_main_passed_backup_confirmation():
    result = evaluate_update(
        branch="main",
        ci_status="passed",
        backup_created=True,
        confirmation="approved",
        proposed_actions=["git_pull", "bootstrap_check", "backup_restore_ready"],
    )

    assert result["status"] == "ready"
    assert result["executed"] is False
    assert result["deploy_allowed"] is True


def test_update_guard_rejects_unknown_actions():
    result = evaluate_payload(
        {
            "branch": "main",
            "ci_status": "passed",
            "backup_created": True,
            "confirmation": "approved",
            "proposed_actions": ["git_pull", "docker_compose_up"],
        }
    )

    assert result["status"] == "blocked"
    assert result["unsafe_actions"] == ["docker_compose_up"]
    assert result["executed"] is False
