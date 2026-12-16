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

    with pytest.raises(TypeError, match="JSON-Liste"):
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


# --- Phase 7: kontrollierter Update-Anwender -------------------------------

import subprocess

from scripts.self_update import apply_update, run_from_payload


def _ready_gate():
    return evaluate_update(
        branch="main",
        ci_status="passed",
        backup_created=True,
        confirmation="approved",
        proposed_actions=["git_pull"],
    )


class _FakeRunner:
    def __init__(self, heads):
        self.calls = []
        self._heads = list(heads)

    def __call__(self, cmd):
        self.calls.append(list(cmd))
        if list(cmd[:2]) == ["git", "rev-parse"]:
            return self._heads.pop(0) + "\n"
        return ""

    def joined(self):
        return [" ".join(c) for c in self.calls]


def test_apply_blocked_when_gate_not_ready():
    gate = evaluate_update(
        branch="feature", ci_status="passed", backup_created=True, confirmation="approved"
    )
    result = apply_update(gate=gate, runner=lambda c: "x", health_check=lambda: True)
    assert result["status"] == "blocked"
    assert result["executed"] is False


def test_apply_success_runs_steps_in_order():
    runner = _FakeRunner(["aaa111", "bbb222"])
    result = apply_update(gate=_ready_gate(), runner=runner, health_check=lambda: True)
    assert result["status"] == "applied"
    assert result["before"] == "aaa111"
    assert result["after"] == "bbb222"
    joined = runner.joined()
    backup_idx = next(i for i, j in enumerate(joined) if "backup.sh" in j)
    ff_idx = joined.index("git merge --ff-only origin/main")
    restart_idx = joined.index("systemctl --user restart clanker-cockpit")
    assert backup_idx < ff_idx < restart_idx


def test_apply_rolls_back_on_failed_health_check():
    runner = _FakeRunner(["aaa111"])
    result = apply_update(gate=_ready_gate(), runner=runner, health_check=lambda: False)
    assert result["status"] == "rolled_back"
    joined = runner.joined()
    assert "git reset --hard aaa111" in joined
    assert joined.count("systemctl --user restart clanker-cockpit") >= 1


def test_apply_rolls_back_when_step_raises():
    def runner(cmd):
        if list(cmd[:2]) == ["git", "rev-parse"]:
            return "aaa111\n"
        if list(cmd[:2]) == ["git", "merge"]:
            raise subprocess.CalledProcessError(1, list(cmd))
        return ""

    result = apply_update(gate=_ready_gate(), runner=runner, health_check=lambda: True)
    assert result["status"] == "rolled_back"
    assert result["before"] == "aaa111"


def test_run_from_payload_without_apply_only_evaluates():
    payload = {
        "branch": "main",
        "ci_status": "passed",
        "backup_created": True,
        "confirmation": "approved",
        "proposed_actions": ["git_pull"],
    }
    result = run_from_payload(payload, apply=False)
    assert result["status"] == "ready"
    assert result.get("executed") is not True
