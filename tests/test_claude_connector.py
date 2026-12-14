from scripts.claude_connector import evaluate_module_run, evaluate_payload


def test_ready_run_without_irreversible_actions():
    result = evaluate_module_run(
        module="beispiel",
        goal="Testvorschlag vorbereiten",
        proposed_actions=["tests", "documentation"],
        evidence=["Unit-Test gruen"],
    )

    assert result["status"] == "ready"
    assert result["requires_confirmation"] is False
    assert result["confirmation_gate"] == "not_required"


def test_irreversible_action_requires_confirmation():
    result = evaluate_module_run(
        module="beispiel",
        goal="Veraenderung freigeben",
        proposed_actions=["merge"],
    )

    assert result["status"] == "needs_confirmation"
    assert result["requires_confirmation"] is True
    assert result["confirmation_gate"] == "pending"


def test_action_phrase_also_requires_confirmation():
    result = evaluate_module_run(
        module="beispiel",
        goal="Veraenderung freigeben",
        proposed_actions=["merge pull request"],
    )

    assert result["status"] == "needs_confirmation"


def test_irreversible_action_accepts_explicit_confirmation():
    result = evaluate_module_run(
        module="beispiel",
        goal="Veraenderung freigeben",
        proposed_actions=["deploy"],
        confirmation="approved",
    )

    assert result["status"] == "ready"
    assert result["confirmation_gate"] == "approved"


def test_missing_goal_is_invalid():
    result = evaluate_module_run(
        module="beispiel",
        goal="",
        proposed_actions=["tests"],
    )

    assert result["status"] == "invalid"


def test_payload_normalizes_values_and_handles_extra_keys():
    result = evaluate_payload(
        {
            "module": "beispiel",
            "goal": "Dokument pruefen",
            "proposed_actions": ["documentation", 42],
            "evidence": ["Test gruen", None],
        }
    )

    assert result["status"] == "ready"
    assert result["proposed_actions"] == ["documentation"]
    assert result["evidence"] == ["Test gruen"]
