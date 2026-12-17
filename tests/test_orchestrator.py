import pytest

from scripts import orchestrator as mns


def _echo(subtask, context):
    return f"R:{subtask}"


# --- Zerlegung / Klassifikation -------------------------------------------


def test_split_single_sentence_stays_one():
    assert mns.split_task("Erkläre warum der Himmel blau ist") == [
        "Erkläre warum der Himmel blau ist"
    ]


def test_split_numbered_list():
    out = mns.split_task("1. Teil eins\n2. Teil zwei\n3. Teil drei")
    assert out == ["Teil eins", "Teil zwei", "Teil drei"]


def test_split_semicolons():
    assert mns.split_task("Aufgabe eins; Aufgabe zwei") == ["Aufgabe eins", "Aufgabe zwei"]


def test_split_multiple_questions():
    out = mns.split_task("Was ist X? Was ist Y?")
    assert len(out) == 2


def test_split_empty():
    assert mns.split_task("   ") == []


def test_split_rejects_non_string():
    with pytest.raises(TypeError):
        mns.split_task(None)  # type: ignore[arg-type]


def test_classify_depth_vs_breadth():
    assert mns.classify_task("Erkläre ein Konzept")["mode"] == "depth"
    assert mns.classify_task("1. a\n2. b")["mode"] == "breadth"


def test_classify_llm_override():
    out = mns.classify_task("Erkläre ein Konzept", llm_call=lambda t: "breadth")
    assert out["mode"] == "breadth"
    assert out["subtasks"]  # nie leer


def test_classify_llm_garbage_falls_back():
    out = mns.classify_task("Erkläre ein Konzept", llm_call=lambda t: "unsinn")
    assert out["mode"] == "depth"


def test_classify_llm_exception_falls_back():
    def boom(_t):
        raise RuntimeError("x")

    assert mns.classify_task("1. a\n2. b", llm_call=boom)["mode"] == "breadth"


# --- Kontext-Isolation ----------------------------------------------------


def test_isolate_context_minimal():
    ctx = mns.isolate_context("sub")
    assert ctx == {"subtask": "sub"}


def test_isolate_context_with_shared():
    ctx = mns.isolate_context("sub", {"kurs": "PuMa"})
    assert ctx["subtask"] == "sub"
    assert ctx["shared"] == {"kurs": "PuMa"}


def test_breadth_workers_do_not_see_siblings():
    seen = {}

    def spy(subtask, context):
        seen[subtask] = sorted(context)
        return subtask

    mns.orchestrate("1. alpha\n2. beta", spy)
    # Kein Worker-Kontext enthält die Geschwister-Teilaufgabe.
    assert seen["alpha"] == ["subtask"]
    assert seen["beta"] == ["subtask"]


# --- Orchestrierung: Tiefe / Breite ---------------------------------------


def test_orchestrate_depth_single_worker():
    calls = []
    out = mns.orchestrate("Eine Frage", lambda s, c: calls.append(s) or "antwort")
    assert out["mode"] == "depth"
    assert len(calls) == 1
    assert out["output"] == "antwort"
    assert out["verification"]["ok"] is True


def test_orchestrate_breadth_fans_out_in_order():
    out = mns.orchestrate("1. eins\n2. zwei\n3. drei", _echo)
    assert out["mode"] == "breadth"
    assert out["output"].splitlines()[0].startswith("R:eins")
    assert "R:drei" in out["output"]
    assert len(out["results"]) == 3


def test_orchestrate_empty_raises():
    with pytest.raises(ValueError):
        mns.orchestrate("  ", _echo)


def test_orchestrate_worker_error_marks_unverified():
    def flaky(subtask, context):
        if "b" in subtask:
            raise RuntimeError("down")
        return "ok"

    out = mns.orchestrate("1. a\n2. b", flaky)
    assert out["status"] == "unverified"
    assert out["verification"]["unit"] is False
    statuses = {r["status"] for r in out["results"]}
    assert statuses == {"ok", "error"}


def test_orchestrate_custom_verifier():
    out = mns.orchestrate("Eine Frage", lambda s, c: "schlecht", verifier=lambda t, o: "gut" in o)
    assert out["verification"]["final"] is False
    assert out["status"] == "unverified"


def test_orchestrate_shared_fact_reaches_workers():
    def w(subtask, context):
        return context.get("shared", {}).get("kurs", "?")

    out = mns.orchestrate("Eine Frage", w, shared={"kurs": "PuMa"})
    assert "PuMa" in out["output"]


def test_trace_has_all_stages():
    out = mns.orchestrate("1. a\n2. b", _echo)
    stages = [s["stage"] for s in out["trace"]]
    assert stages[0] == "input"
    assert "classify" in stages and "route" in stages
    assert "aggregate" in stages and "verify" in stages


def test_render_trace_is_text():
    out = mns.orchestrate("Eine Frage", _echo)
    text = mns.render_trace(out)
    assert "MNS-Lauf" in text and "Verifikation" in text


def test_aggregate_skips_failures():
    results = [
        {"status": "ok", "result": "a"},
        {"status": "error", "result": ""},
        {"status": "ok", "result": "b"},
    ]
    assert mns.aggregate(results) == "a\n\nb"
