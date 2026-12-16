import pytest

from skills.studypilot.scripts import compare, library
from skills.studypilot.scripts.document import DocumentContent, DocumentPage


def _analysis(title, author, year, question, method, results, gaps):
    return {
        "bibliographic_information": {"title": title, "authors": author, "year": year},
        "executive_summary": "Neutraler Beispielbefund.",
        "research_question_and_objectives": question,
        "methodology": method,
        "central_results": results,
        "research_gaps": {"author_stated": gaps, "own_inferences": []},
    }


def _seed(database):
    library.save_document(
        _analysis(
            "Studie A", "Ada Beispiel", "2024",
            "Wirkt Digitalisierung in der Verwaltung?",
            "Quantitative Umfrage, n=500",
            "Positiver Effekt auf Bearbeitungszeit.",
            ["Nur eine Behörde untersucht"],
        ),
        DocumentContent((DocumentPage(1, "Einleitung A."),)),
        model="gemini-free",
        document_id="doc-a",
        database_path=database,
    )
    library.save_document(
        _analysis(
            "Studie B", "Ben Beispiel", "2025",
            "Welche Hürden bremsen Verwaltungsdigitalisierung?",
            "Qualitative Interviews, n=12",
            "Kulturelle Hürden dominieren.",
            ["Kleine Stichprobe"],
        ),
        DocumentContent((DocumentPage(1, "Einleitung B."),)),
        model="groq-free",
        document_id="doc-b",
        database_path=database,
    )


def test_build_matrix_from_all_documents(tmp_path):
    database = tmp_path / "library.sqlite3"
    _seed(database)
    rows = compare.build_matrix(database_path=database)
    assert len(rows) == 2
    by_author = {row["Autor"]: row for row in rows}
    assert by_author["Ada Beispiel"]["Jahr"] == "2024"
    assert "Quantitative" in by_author["Ada Beispiel"]["Methodik"]
    assert by_author["Ben Beispiel"]["Limitationen/Lücken"] == "Kleine Stichprobe"


def test_build_matrix_requires_two_documents(tmp_path):
    database = tmp_path / "library.sqlite3"
    library.save_document(
        _analysis("Nur eine", "Solo", "2024", "?", "?", "?", []),
        DocumentContent((DocumentPage(1, "x"),)),
        model="gemini-free",
        document_id="solo",
        database_path=database,
    )
    with pytest.raises(compare.CompareError):
        compare.build_matrix(database_path=database)


def test_build_matrix_rejects_missing_document(tmp_path):
    database = tmp_path / "library.sqlite3"
    _seed(database)
    with pytest.raises(compare.CompareError):
        compare.build_matrix(["doc-a", "does-not-exist"], database_path=database)


def test_matrix_markdown_has_header_and_rows(tmp_path):
    database = tmp_path / "library.sqlite3"
    _seed(database)
    rows = compare.build_matrix(database_path=database)
    markdown = compare.matrix_to_markdown(rows)
    lines = markdown.splitlines()
    assert lines[0].startswith("| Autor | Jahr |")
    assert lines[1].count("---") == len(compare.MATRIX_COLUMNS)
    assert len(lines) == 2 + len(rows)


def test_compare_documents_with_mocked_synthesis(tmp_path):
    database = tmp_path / "library.sqlite3"
    _seed(database)
    captured = {}

    def fake_llm(prompt):
        captured["prompt"] = prompt
        return "1. Gemeinsame Erkenntnisse\n- Digitalisierung hilft."

    result = compare.compare_documents(
        database_path=database, synthesize_llm=True, llm_call=fake_llm, model="groq-free"
    )
    assert result["status"] == "ok"
    assert result["count"] == 2
    assert result["synthesis_source"] == "llm"
    assert "Gemeinsame Erkenntnisse" in result["synthesis"]
    # Synthese darf nur auf der Tabelle beruhen (keine Rohtexte erfinden).
    assert "| Autor | Jahr |" in captured["prompt"]


def test_synthesis_rejects_disallowed_model(tmp_path):
    database = tmp_path / "library.sqlite3"
    _seed(database)
    rows = compare.build_matrix(database_path=database)
    with pytest.raises(compare.CompareError):
        compare.synthesize(rows, llm_call=lambda _p: "x", model="gpt-4o")
