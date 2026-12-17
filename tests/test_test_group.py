from scripts import test_group as tg


def _exec_all_ok(name):
    return True, "ok"


def _exec_lint_fails(name):
    return (name != "lint"), ("ruff: 1 Fehler" if name == "lint" else "ok")


def _exec_tests_fail(name):
    return (name != "tests"), ("3 failed" if name == "tests" else "ok")


def test_run_all_green_is_ok():
    result = tg.run(_exec_all_ok)
    assert result["verdict"] == "ok"
    assert any("Alles gruen" in h for h in result["hints"])


def test_non_critical_failure_is_degraded():
    result = tg.run(_exec_lint_fails)
    assert result["verdict"] == "degraded"
    assert any("lint" in h for h in result["hints"])


def test_critical_failure_is_broken():
    result = tg.run(_exec_tests_fail)
    assert result["verdict"] == "broken"
    assert any("KRITISCH" in h for h in result["hints"])


def test_evaluate_unknown_when_empty():
    assert tg.evaluate([]) == "unknown"


def test_run_checks_handles_executor_exception():
    def boom(name):
        raise RuntimeError("executor kaputt")

    results = tg.run_checks(boom, names=["tests"])
    assert results[0].ok is False
    assert "executor kaputt" in results[0].detail


def test_optimization_is_proposals_only():
    result = tg.run(_exec_lint_fails)
    assert "Vorschlaege" in result["note"] or "Vorschlag" in result["note"] or "automatisch" in result["note"]


def test_render_is_text():
    text = tg.render(tg.run(_exec_lint_fails))
    assert "Test-/Optimierungs-Gruppe" in text
    assert "lint" in text


def test_shell_executor_unknown_check():
    ok, detail = tg.shell_executor("health")
    assert ok is False
    assert "health" in detail


def test_custom_check_names():
    results = tg.run_checks(_exec_all_ok, names=["tests", "lint"])
    assert [r.name for r in results] == ["tests", "lint"]
