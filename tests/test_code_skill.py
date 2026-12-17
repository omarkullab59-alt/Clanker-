import shutil

import pytest

from skills.code.scripts import code_skill as cs

# --- Sprach-Erkennung -----------------------------------------------------


def test_detect_language_defaults_to_python():
    assert cs.detect_language("mach irgendwas sinnvolles") == "python"


def test_detect_language_from_hints():
    assert cs.detect_language("schreib ein Node-Skript mit javascript") == "javascript"
    assert cs.detect_language("ein bash shell-skript bitte") == "bash"
    assert cs.detect_language("ein kleines C-Programm mit pointer") == "c"


def test_detect_language_rejects_non_string():
    with pytest.raises(TypeError):
        cs.detect_language(123)  # type: ignore[arg-type]


def test_supported_languages_contains_core():
    langs = cs.supported_languages()
    assert {"python", "javascript", "bash", "c"} <= set(langs)


# --- Scanner --------------------------------------------------------------


def test_scan_blocks_network():
    report = cs.scan_code("import requests\nrequests.get('http://x')")
    assert report.blocked
    assert any(f.category == "netz" for f in report.findings)


def test_scan_blocks_process_and_filesystem():
    r1 = cs.scan_code("import os\nos.system('ls')")
    assert r1.blocked and any(f.category == "prozess" for f in r1.findings)
    r2 = cs.scan_code("import shutil\nshutil.rmtree('/tmp/x')")
    assert r2.blocked and any(f.category == "dateisystem" for f in r2.findings)


def test_scan_warns_but_does_not_block_eval():
    report = cs.scan_code("y = eval('1+1')")
    assert not report.blocked
    assert any(f.severity == "warn" for f in report.findings)


def test_scan_clean_code_has_no_findings():
    report = cs.scan_code("print(sum(range(10)))")
    assert not report.blocked
    assert report.findings == []


def test_scan_reports_line_numbers():
    report = cs.scan_code("x = 1\nimport socket\n")
    assert any(f.line == 2 for f in report.findings)


# --- Gate: ohne Bestaetigung wird nichts ausgefuehrt ----------------------


def test_run_code_gated_without_allow_run():
    result = cs.run_code("print('hi')", "python")
    assert result["status"] == "needs_confirmation"
    assert "safety" in result
    assert "stdout" not in result


def test_run_code_blocks_dangerous_even_with_allow_run():
    result = cs.run_code("import os\nos.system('echo hi')", "python", allow_run=True)
    assert result["status"] == "blocked"
    assert result["safety"]["blocked"] is True


def test_run_code_empty_raises():
    with pytest.raises(ValueError):
        cs.run_code("   ", "python", allow_run=True)


def test_run_code_unknown_language_raises():
    with pytest.raises(ValueError):
        cs.run_code("print(1)", "fortran", allow_run=True)


# --- Echte Ausfuehrung (nur wenn python3 vorhanden) -----------------------

_HAS_PY = shutil.which("python3") is not None


@pytest.mark.skipif(not _HAS_PY, reason="python3 nicht vorhanden")
def test_run_code_executes_clean_python():
    result = cs.run_code("print(6 * 7)", "python", allow_run=True)
    assert result["status"] == "ok"
    assert result["returncode"] == 0
    assert result["stdout"].strip() == "42"


@pytest.mark.skipif(not _HAS_PY, reason="python3 nicht vorhanden")
def test_run_code_reports_runtime_error():
    result = cs.run_code("raise SystemExit(3)", "python", allow_run=True)
    assert result["status"] == "error"
    assert result["returncode"] == 3


@pytest.mark.skipif(not _HAS_PY, reason="python3 nicht vorhanden")
def test_run_code_timeout():
    # Wanduhr-Timeout (1s) soll vor dem CPU-Limit (Default 5s) greifen.
    result = cs.run_code(
        "while True:\n    pass",
        "python",
        allow_run=True,
        timeout=1.0,
    )
    assert result["status"] == "timeout"


@pytest.mark.skipif(not _HAS_PY, reason="python3 nicht vorhanden")
def test_run_code_stdin():
    result = cs.run_code(
        "import sys\nprint(sys.stdin.read().strip().upper())",
        "python",
        allow_run=True,
        stdin="hallo",
    )
    assert result["status"] == "ok"
    assert result["stdout"].strip() == "HALLO"


def test_run_code_unavailable_language(monkeypatch):
    monkeypatch.setattr(cs.shutil, "which", lambda _b: None)
    result = cs.run_code("print(1)", "python", allow_run=True)
    assert result["status"] == "unavailable"
    assert "python3" in result["missing"]


# --- Generierung / solve mit Stub-llm_call --------------------------------


def _stub_llm(message, model, system_prompt):
    return "Hier ist der Code:\n```python\nprint('hallo welt')\n```\nFertig."


def test_generate_code_strips_fences():
    out = cs.generate_code("sag hallo", language="python", llm_call=_stub_llm)
    assert out["status"] == "ok"
    assert out["code"] == "print('hallo welt')"
    assert out["language"] == "python"


def test_generate_code_empty_task_raises():
    with pytest.raises(ValueError):
        cs.generate_code("", llm_call=_stub_llm)


def test_strip_code_fences_without_fence():
    assert cs.strip_code_fences("  nur text  ") == "nur text"


@pytest.mark.skipif(not _HAS_PY, reason="python3 nicht vorhanden")
def test_solve_runs_when_allowed():
    out = cs.solve("sag hallo", language="python", llm_call=_stub_llm, allow_run=True)
    assert out["status"] == "ok"
    assert out["execution"]["stdout"].strip() == "hallo welt"


def test_solve_stays_gated_by_default():
    out = cs.solve("sag hallo", language="python", llm_call=_stub_llm)
    assert out["status"] == "needs_confirmation"
    assert out["execution"]["status"] == "needs_confirmation"


# --- Test-getriebene Schleife ---------------------------------------------


class _SeqLLM:
    """Gibt nacheinander die vorgegebenen Code-Snippets als Codeblock zurueck."""

    def __init__(self, codes):
        self.codes = codes
        self.calls = 0

    def __call__(self, message, model, system_prompt):
        code = self.codes[min(self.calls, len(self.codes) - 1)]
        self.calls += 1
        return "```python\n" + code + "\n```"


def test_solve_with_tests_empty_tests_raises():
    with pytest.raises(ValueError):
        cs.solve_with_tests("x", "   ", llm_call=_SeqLLM(["print(1)"]), allow_run=True)


def test_solve_with_tests_gated_by_default():
    out = cs.solve_with_tests(
        "addiere", "assert add(2,3)==5", llm_call=_SeqLLM(["def add(a,b): return a+b"])
    )
    assert out["status"] == "needs_confirmation"
    assert out["execution"]["status"] == "needs_confirmation"
    assert out["rounds"] == []


@pytest.mark.skipif(not _HAS_PY, reason="python3 nicht vorhanden")
def test_solve_with_tests_passes_first_round():
    out = cs.solve_with_tests(
        "addiere",
        "assert add(2,3)==5",
        llm_call=_SeqLLM(["def add(a,b):\n    return a+b"]),
        allow_run=True,
    )
    assert out["status"] == "passed"
    assert out["attempts"] == 1


@pytest.mark.skipif(not _HAS_PY, reason="python3 nicht vorhanden")
def test_solve_with_tests_fixes_on_second_round():
    llm = _SeqLLM(["def add(a,b):\n    return a-b", "def add(a,b):\n    return a+b"])
    out = cs.solve_with_tests("addiere", "assert add(2,3)==5", llm_call=llm, allow_run=True)
    assert out["status"] == "passed"
    assert out["attempts"] == 2
    assert out["rounds"][0]["status"] == "error"
    assert out["rounds"][1]["status"] == "ok"


@pytest.mark.skipif(not _HAS_PY, reason="python3 nicht vorhanden")
def test_solve_with_tests_fails_after_max_rounds():
    llm = _SeqLLM(["def add(a,b):\n    return a-b"])  # bleibt falsch
    out = cs.solve_with_tests(
        "addiere", "assert add(2,3)==5", llm_call=llm, allow_run=True, max_rounds=2
    )
    assert out["status"] == "failed"
    assert out["attempts"] == 2


def test_solve_with_tests_blocks_dangerous_code():
    llm = _SeqLLM(["import os\nos.system('echo hi')"])
    out = cs.solve_with_tests("x", "assert True", llm_call=llm, allow_run=True)
    assert out["status"] == "failed"
    assert out["rounds"][0]["status"] == "blocked"


def test_revise_code_strips_fences():
    llm = _SeqLLM(["def add(a,b):\n    return a+b"])
    fixed = cs.revise_code("addiere", "def add(a,b): return a-b", "AssertionError", llm_call=llm)
    assert "return a+b" in fixed


# --- Modell-Routing -------------------------------------------------------


def test_model_for_default_without_env(monkeypatch):
    monkeypatch.delenv("CLANKER_MODEL_CODE", raising=False)
    assert cs.model_for("generate") is None
    assert cs.model_for("generate", default="x") == "x"


def test_model_for_reads_env(monkeypatch):
    monkeypatch.setenv("CLANKER_MODEL_PLAN", "gemini-free")
    monkeypatch.setenv("CLANKER_MODEL_REVIEW", "groq-free")
    assert cs.model_for("plan") == "gemini-free"
    assert cs.model_for("review") == "groq-free"


def test_model_for_unknown_phase_returns_default():
    assert cs.model_for("unbekannt", default="d") == "d"


def test_generate_code_uses_routed_model(monkeypatch):
    monkeypatch.setenv("CLANKER_MODEL_CODE", "groq-free")
    seen = {}

    def llm(message, model, system_prompt):
        seen["model"] = model
        return "```python\nprint(1)\n```"

    out = cs.generate_code("tu was", language="python", llm_call=llm)
    assert seen["model"] == "groq-free"
    assert out["model"] == "groq-free"


def test_explicit_model_overrides_env(monkeypatch):
    monkeypatch.setenv("CLANKER_MODEL_CODE", "groq-free")
    seen = {}

    def llm(message, model, system_prompt):
        seen["model"] = model
        return "```python\nprint(1)\n```"

    cs.generate_code("tu was", language="python", llm_call=llm, model="explizit")
    assert seen["model"] == "explizit"


# --- Selbst-Check: check_code ---------------------------------------------


def test_check_code_accepts_valid_python():
    assert cs.check_code("x = 1 + 1\nprint(x)")["ok"] is True


def test_check_code_flags_syntax_error():
    result = cs.check_code("def f(:\n    pass")
    assert result["ok"] is False
    assert result["errors"]


def test_check_code_does_not_execute():
    # Haette der Check ausgefuehrt, wuerde das eine Ausnahme werfen; Syntax ist aber ok.
    assert cs.check_code("raise SystemExit('nie ausgefuehrt')")["ok"] is True


def test_check_code_unknown_language_raises():
    with pytest.raises(ValueError):
        cs.check_code("x", "fortran")


def test_check_code_unavailable_when_binary_missing(monkeypatch):
    monkeypatch.setattr(cs.shutil, "which", lambda _b: None)
    result = cs.check_code("console.log(1)", "javascript")
    assert result["ok"] is None


@pytest.mark.skipif(not _HAS_PY, reason="python3 nicht vorhanden")
def test_solve_with_tests_fixes_syntax_before_running():
    # Runde 1: Syntaxfehler -> wird ohne Lauf erkannt und ausgebessert.
    llm = _SeqLLM(["def add(a,b)\n    return a+b", "def add(a,b):\n    return a+b"])
    out = cs.solve_with_tests("addiere", "assert add(2,3)==5", llm_call=llm, allow_run=True)
    assert out["status"] == "passed"
    assert out["rounds"][0]["status"] == "syntax_error"
    assert out["rounds"][1]["status"] == "ok"


# --- Review-Schicht -------------------------------------------------------


def test_review_code_parses_ok_json():
    out = cs.review_code("addiere", "def add(a,b): return a+b",
                         llm_call=lambda m, mo, s: '{"verdict":"ok","issues":[]}')
    assert out["verdict"] == "ok"
    assert out["issues"] == []


def test_review_code_parses_issues_with_surrounding_text():
    raw = 'Mein Urteil: {"verdict":"issues","issues":["Grenzfall fehlt","kein Typcheck"]}'
    out = cs.review_code("x", "code", llm_call=lambda m, mo, s: raw)
    assert out["verdict"] == "issues"
    assert len(out["issues"]) == 2


def test_review_code_heuristic_fallback_ok():
    out = cs.review_code("x", "code", llm_call=lambda m, mo, s: "sieht ok aus")
    assert out["verdict"] == "ok"


def test_review_code_unknown_when_unclear():
    out = cs.review_code("x", "code", llm_call=lambda m, mo, s: "schwer zu sagen, evtl fehler")
    assert out["verdict"] == "unknown"


def test_review_code_uses_review_model(monkeypatch):
    monkeypatch.setenv("CLANKER_MODEL_REVIEW", "gemini-free")
    seen = {}

    def llm(message, model, system_prompt):
        seen["model"] = model
        return '{"verdict":"ok","issues":[]}'

    cs.review_code("x", "code", llm_call=llm)
    assert seen["model"] == "gemini-free"


def test_review_code_empty_code_raises():
    with pytest.raises(ValueError):
        cs.review_code("x", "   ", llm_call=lambda m, mo, s: "{}")


@pytest.mark.skipif(not _HAS_PY, reason="python3 nicht vorhanden")
def test_solve_with_tests_attaches_review_on_pass():
    gen = _SeqLLM(["def add(a,b):\n    return a+b"])
    out = cs.solve_with_tests(
        "addiere", "assert add(2,3)==5", llm_call=gen, allow_run=True, review=True
    )
    assert out["status"] == "passed"
    assert "review" in out
    assert out["review"]["verdict"] in {"ok", "issues", "unknown"}
