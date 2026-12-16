import importlib.util

import pytest

from skills.studypilot.scripts import analysis, export


def blank_analysis():
    return {
        "bibliographic_information": {
            field: "" for field in analysis._BIBLIOGRAPHIC_FIELDS
        },
        "executive_summary": "",
        "research_question_and_objectives": "",
        "theoretical_background": "",
        "methodology": "",
        "central_results": "",
        "key_findings": [],
        "key_quotes": [],
        "critical_evaluation": {"author_position": "", "own_assessment": ""},
        "research_gaps": {"author_stated": [], "own_inferences": []},
        "literature_review": {
            category: [] for category in analysis._REFERENCE_CATEGORIES
        },
        "overall_conclusion": "",
    }


def test_analysis_markdown_export_is_deterministic_and_has_twelve_sections():
    content = blank_analysis()
    content["bibliographic_information"]["title"] = "Beispielstudie"

    first = export.export_analysis(content, "md")
    second = export.export_analysis(content, "md")
    rendered = first.content.decode("utf-8")

    assert first == second
    assert first.extension == "md"
    assert rendered.startswith("# Literatur-Analyse")
    assert rendered.count("\n## ") == 12
    assert "Beispielstudie" in rendered


def test_comparison_markdown_export_is_deterministic():
    matrix = [
        {
            "Autor": "Ada Beispiel",
            "Jahr": "2024",
            "Forschungsfrage": "Frage?",
            "Methodik": "Interview",
            "Ergebnisse": "Befund",
            "Limitationen/Lücken": "Keine Angabe",
        }
    ]

    first = export.export_comparison(matrix, "md")
    second = export.export_comparison(matrix, "md")

    assert first == second
    assert "Ada Beispiel" in first.content.decode("utf-8")


@pytest.mark.parametrize("file_format", ["docx", "pdf"])
def test_comparison_matrix_exports_to_optional_formats_when_available(file_format):
    matrix = [
        {
            "Autor": "Ada Beispiel",
            "Jahr": "2024",
            "Forschungsfrage": "Frage?",
            "Methodik": "Interview",
            "Ergebnisse": "Befund",
            "Limitationen/Lücken": "Keine Angabe",
        }
    ]
    module = "docx" if file_format == "docx" else "reportlab"
    if not importlib.util.find_spec(module):
        with pytest.raises(export.ExportDependencyError):
            export.export_comparison(matrix, file_format)
        return

    artifact = export.export_comparison(matrix, file_format)

    assert artifact.content
    assert artifact.extension == file_format


@pytest.mark.parametrize(
    ("file_format", "dependency", "signature"),
    [
        ("docx", "python-docx", b"PK"),
        ("pdf", "reportlab", b"%PDF"),
    ],
)
def test_optional_formats_export_or_report_missing_dependency(
    file_format,
    dependency,
    signature,
):
    if importlib.util.find_spec("docx" if file_format == "docx" else "reportlab"):
        artifact = export.render_export("# Beispiel\n\nText mit Umlaut Ä.", file_format)
        assert artifact.content.startswith(signature)
        assert artifact.extension == file_format
    else:
        with pytest.raises(export.ExportDependencyError, match=dependency):
            export.render_export("# Beispiel\n", file_format)


def test_unknown_format_returns_clear_error():
    with pytest.raises(export.ExportError, match="md, docx oder pdf"):
        export.render_export("Text", "html")
