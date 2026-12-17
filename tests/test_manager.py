import pytest

from scripts.manager import default_checker, managed_worker


def test_default_checker_ok():
    ok, note = default_checker("x", "eine Antwort")
    assert ok is True and note == ""


def test_default_checker_flags_empty_and_markers():
    assert default_checker("x", "")[0] is False
    assert default_checker("x", "[Ministerium LLM nicht erreichbar]")[0] is False


def test_managed_worker_passes_good_result_without_retry():
    calls = []

    def worker(subtask, context):
        calls.append(context.get("manager_note"))
        return "gut"

    out = managed_worker(worker)("frage", {})
    assert out == "gut"
    assert calls == [None]  # kein zweiter Versuch


def test_managed_worker_retries_with_note():
    calls = []

    def worker(subtask, context):
        calls.append(context.get("manager_note"))
        return "" if len(calls) == 1 else "jetzt gut"

    out = managed_worker(worker, max_rounds=2)("frage", {})
    assert out == "jetzt gut"
    assert calls[0] is None
    assert calls[1]  # beim zweiten Versuch lag eine Manager-Notiz an


def test_managed_worker_bounded():
    calls = []

    def worker(subtask, context):
        calls.append(1)
        return ""  # bleibt schlecht

    out = managed_worker(worker, max_rounds=3)("frage", {})
    assert out == ""
    assert len(calls) == 3  # nicht mehr als max_rounds


def test_managed_worker_custom_checker():
    def checker(subtask, result):
        return ("ZIEL" in result), "mehr ZIEL bitte"

    def worker(subtask, context):
        return "ZIEL erreicht" if context.get("manager_note") else "daneben"

    out = managed_worker(worker, checker=checker, max_rounds=2)("frage", {})
    assert out == "ZIEL erreicht"


def test_managed_worker_invalid_rounds():
    with pytest.raises(ValueError):
        managed_worker(lambda s, c: "x", max_rounds=0)


def test_managed_worker_isolation_note_not_leaked_to_original_context():
    ctx = {"subtask": "frage"}

    def worker(subtask, context):
        return "" if "manager_note" not in context else "ok"

    managed_worker(worker, max_rounds=2)("frage", ctx)
    assert "manager_note" not in ctx  # Original-Kontext bleibt unveraendert
