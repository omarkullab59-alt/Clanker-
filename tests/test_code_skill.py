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
    result = cs.run_code(
        "while True:\n    pass",
        "python",
        allow_run=True,
        timeout=1.0,
        cpu_seconds=1,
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
