import importlib.util
from pathlib import Path

from skills.studypilot.scripts.document import DocumentContent

ROOT = Path(__file__).parents[1]
PIPELINE = ROOT / "skills/studypilot/scripts/pipeline.py"
SPEC = importlib.util.spec_from_file_location("studypilot_pipeline", PIPELINE)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_blocks_protected_file_before_reading(tmp_path):
    protected_file = tmp_path / "confidential_notes.md"
    patterns = tmp_path / "patterns.txt"
    patterns.write_text("confidential\n", encoding="utf-8")

    result = MODULE.run_pipeline(protected_file, patterns)

    assert result["status"] == "blocked"
    assert "blockiert" in result["message"]
    assert result["cards_tsv"] == ""


def test_normal_markdown_produces_cards_and_marks_uncited_summary(tmp_path):
    source = tmp_path / "notes.md"
    source.write_text("Verwaltung: Öffentliche Aufgaben [Beispielquelle]\n", encoding="utf-8")
    patterns = tmp_path / "patterns.txt"
    patterns.write_text("# nur Kommentare\n", encoding="utf-8")

    result = MODULE.run_pipeline(source, patterns)

    assert result["status"] == "ok"
    assert result["citation_status"] == "zitat_vorhanden"
    assert result["cards"] == [("Was bedeutet Verwaltung?", "Öffentliche Aufgaben [Beispielquelle]")]
    assert result["cards_tsv"] == (
        "Was bedeutet Verwaltung?\tÖffentliche Aufgaben [Beispielquelle]"
    )


def test_uncited_result_is_explicitly_unconfirmed(tmp_path):
    source = tmp_path / "notes.txt"
    source.write_text("Konzept: Eine neutrale Beispieldarstellung.\n", encoding="utf-8")
    patterns = tmp_path / "patterns.txt"
    patterns.write_text("", encoding="utf-8")

    result = MODULE.run_pipeline(source, patterns)

    assert result["citation_status"] == "unbestätigt"


def test_missing_file_is_an_explicit_error(tmp_path):
    missing = tmp_path / "missing.md"
    patterns = tmp_path / "patterns.txt"
    patterns.write_text("", encoding="utf-8")

    result = MODULE.run_pipeline(missing, patterns)

    assert result["status"] == "error"
    assert "nicht gefunden" in result["message"]
    assert result["cards"] == []


def test_pipeline_propagates_document_extraction_errors(tmp_path, monkeypatch):
    source = tmp_path / "scan.pdf"
    source.write_bytes(b"not-a-real-pdf")
    patterns = tmp_path / "patterns.txt"
    patterns.write_text("", encoding="utf-8")
    monkeypatch.setattr(
        MODULE.document,
        "extract_document",
        lambda _source: DocumentContent((), ("OCR backend fehlt",), error=True),
    )

    result = MODULE.run_pipeline(source, patterns)

    assert result["status"] == "error"
    assert result["message"] == "OCR backend fehlt"
    assert result["summary"] == ""


def test_pipeline_returns_prioritized_sections(tmp_path):
    source = tmp_path / "demo.md"
    source.write_text(
        "Einleitung\nPrüfungsrelevant: Verwaltungsreform\nLiteratur\n",
        encoding="utf-8",
    )
    patterns = tmp_path / "patterns.txt"
    patterns.write_text("", encoding="utf-8")

    result = MODULE.run_pipeline(source, patterns, importance_hints=["prüfung"])

    assert result["prioritized_sections"][0] == (
        "Prüfungsrelevant: Verwaltungsreform"
    )


def test_full_analysis_is_optional_and_preserves_summary_and_cards(
    tmp_path,
    monkeypatch,
):
    source = tmp_path / "demo.md"
    source.write_text("Verwaltung: Öffentliche Aufgaben\n", encoding="utf-8")
    patterns = tmp_path / "patterns.txt"
    patterns.write_text("", encoding="utf-8")
    monkeypatch.setattr(
        MODULE,
        "analyze_extracted_document",
        lambda _document, llm_call=None, model="gemini-free": {
            "overall_conclusion": "Beispiel-Fazit."
        },
    )
    monkeypatch.setattr(
        MODULE.analysis,
        "to_markdown",
        lambda _result: "# Analyse",
    )

    result = MODULE.run_pipeline(
        source,
        patterns,
        full_analysis=True,
        analysis_llm=lambda _prompt: "mock",
    )

    assert result["status"] == "ok"
    assert result["summary"] == "Verwaltung: Öffentliche Aufgaben\n"
    assert result["cards"]
    assert result["analysis_status"] == "ok"
    assert result["analysis_markdown"] == "# Analyse"


def test_pipeline_stores_successful_analysis_only_when_requested(
    tmp_path,
    monkeypatch,
):
    source = tmp_path / "demo.md"
    source.write_text("Neutraler Beispieltext.\n", encoding="utf-8")
    patterns = tmp_path / "patterns.txt"
    patterns.write_text("", encoding="utf-8")
    saved = []
    monkeypatch.setattr(
        MODULE,
        "analyze_extracted_document",
        lambda _document, llm_call=None, model="gemini-free": {
            "bibliographic_information": {"title": "Beispiel"}
        },
    )
    monkeypatch.setattr(MODULE.analysis, "to_markdown", lambda _result: "# Analyse")
    monkeypatch.setattr(
        MODULE.library,
        "save_document",
        lambda analysis, extracted, **kwargs: (
            saved.append((analysis, extracted, kwargs)) or "example-id"
        ),
    )

    without_library = MODULE.run_pipeline(
        source,
        patterns,
        full_analysis=True,
        analysis_llm=lambda _prompt: "mock",
    )
    with_library = MODULE.run_pipeline(
        source,
        patterns,
        full_analysis=True,
        analysis_llm=lambda _prompt: "mock",
        store_analysis=True,
        library_path=tmp_path / "library.sqlite3",
        document_id="example-id",
        keywords=["Verwaltung"],
        topics=["Öffentliche Dienste"],
    )

    assert "library_document_id" not in without_library
    assert with_library["library_document_id"] == "example-id"
    assert len(saved) == 1
    assert saved[0][2]["model"] == "gemini-free"
    assert saved[0][2]["document_id"] == "example-id"
    assert saved[0][2]["keywords"] == ["Verwaltung"]
    assert saved[0][2]["topics"] == ["Öffentliche Dienste"]
