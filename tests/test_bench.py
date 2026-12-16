import json

from scripts.bench import (
    Measurement,
    compare_baseline,
    estimate_tokens,
    measure,
    run_suite,
    save_report,
    to_markdown,
)


def test_estimate_tokens_is_zero_for_empty_and_scales_with_length():
    assert estimate_tokens("") == 0
    assert estimate_tokens("    ") == 0
    assert estimate_tokens("abcd") == 1
    assert estimate_tokens("a" * 400) == 100


def test_measure_records_time_tokens_and_success():
    # Uhr injizieren: zwei Ablesungen -> 0.5 s
    ticks = iter([10.0, 10.5])
    m = measure("case", lambda: "x" * 40, prompt="y" * 40, clock=lambda: next(ticks))
    assert isinstance(m, Measurement)
    assert m.ok is True
    assert m.seconds == 0.5
    assert m.input_tokens == 10
    assert m.output_tokens == 10
    assert m.error is None


def test_measure_captures_errors_without_raising():
    def boom():
        raise ValueError("kaputt")

    m = measure("fail", boom, prompt="abcd")
    assert m.ok is False
    assert "ValueError: kaputt" in m.error
    assert m.output_tokens == 0


def test_measure_serializes_non_string_output_for_token_estimate():
    m = measure("json", lambda: {"a": 1, "b": "zwei"}, clock=lambda: 0.0)
    assert m.output_tokens > 0


def test_run_suite_and_markdown():
    clock = lambda: 0.0
    cases = [
        {"name": "a", "func": lambda: "hallo", "prompt": "x"},
        {"name": "b", "func": lambda: "welt welt", "prompt": "yy"},
    ]
    results = run_suite(cases, clock=clock)
    assert [m.name for m in results] == ["a", "b"]
    md = to_markdown(results)
    assert md.splitlines()[0].startswith("| Fall | Zeit (s) |")
    assert "| a |" in md and "| b |" in md


def test_save_report_writes_json(tmp_path):
    results = [Measurement(name="a", seconds=1.0, input_tokens=5, output_tokens=7, ok=True)]
    out = tmp_path / "baseline.json"
    save_report(results, out)
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data[0]["name"] == "a"
    assert data[0]["output_tokens"] == 7


def test_compare_baseline_reports_percent_change():
    before = [Measurement("chat", seconds=2.0, input_tokens=10, output_tokens=100, ok=True)]
    after = [Measurement("chat", seconds=1.0, input_tokens=10, output_tokens=60, ok=True)]
    report = compare_baseline(before, after)
    assert report[0]["seconds_change_pct"] == -50.0
    assert report[0]["out_tokens_change_pct"] == -40.0


def test_compare_baseline_handles_missing_case():
    report = compare_baseline([], [Measurement("neu", 1.0, 1, 1, True)])
    assert report[0]["note"] == "kein Baseline-Wert"
