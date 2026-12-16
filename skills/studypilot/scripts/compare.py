"""Phase 5 – Mehrfach-Dokument-Vergleich für StudyPilot.

Baut aus den in der Bibliothek (Phase 3) gespeicherten Analysen (Phase 2) eine
Vergleichsmatrix (Autor · Jahr · Forschungsfrage · Methodik · Ergebnisse ·
Limitationen/Lücken). Die Matrix nutzt AUSSCHLIESSLICH gespeicherte Daten –
es wird nichts erfunden. Eine optionale Synthese (gemeinsame/widersprüchliche
Erkenntnisse, methodische Unterschiede, übergreifende Forschungslücken) läuft
nur über die freien Modelle (gemini-free/groq-free), hart erzwungen über
``analysis.ALLOWED_MODELS``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from . import analysis, library

LLMCall = analysis.LLMCall

MATRIX_COLUMNS = (
    "Autor",
    "Jahr",
    "Forschungsfrage",
    "Methodik",
    "Ergebnisse",
    "Limitationen/Lücken",
)

_NOT_GIVEN = "Nicht angegeben"

_SYNTHESIS_PROMPT = (
    "Du vergleichst wissenschaftliche Arbeiten AUSSCHLIESSLICH anhand der folgenden "
    "Tabelle. Erfinde nichts; was sich nicht aus der Tabelle ableiten lässt, "
    "kennzeichne mit 'Nicht ableitbar'. Antworte in kurzen Stichpunkten unter genau "
    "diesen vier Überschriften:\n"
    "1. Gemeinsame Erkenntnisse\n"
    "2. Widersprüchliche Ergebnisse\n"
    "3. Methodische Unterschiede\n"
    "4. Übergreifende Forschungslücken\n\n"
    "Vergleichstabelle:\n{table}"
)


class CompareError(ValueError):
    """Ein Vergleich konnte nicht gebildet werden."""


def _trim(text: object, limit: int = 240) -> str:
    collapsed = " ".join(str(text or "").split())
    if not collapsed:
        return _NOT_GIVEN
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 1].rstrip() + "…"


def _row_from_document(doc: dict[str, Any]) -> dict[str, str]:
    an = doc.get("analysis") or {}
    gaps = an.get("research_gaps")
    stated = gaps.get("author_stated") if isinstance(gaps, dict) else None
    if isinstance(stated, list) and stated:
        limitations = _trim("; ".join(str(item) for item in stated if str(item).strip()))
    else:
        limitations = _NOT_GIVEN
    return {
        "document_id": str(doc.get("document_id") or ""),
        "Titel": _trim(doc.get("title")),
        "Autor": _trim(doc.get("authors")),
        "Jahr": _trim(doc.get("year")),
        "Forschungsfrage": _trim(an.get("research_question_and_objectives")),
        "Methodik": _trim(an.get("methodology")),
        "Ergebnisse": _trim(an.get("central_results")),
        "Limitationen/Lücken": limitations,
    }


def build_matrix(
    document_ids: Sequence[str] | None = None,
    *,
    database_path: object = None,
) -> list[dict[str, str]]:
    """Vergleichsmatrix aus gespeicherten Dokumenten (mind. zwei)."""
    if document_ids is None:
        ids = [doc["document_id"] for doc in library.list_documents(database_path=database_path)]
    else:
        ids = [str(identifier) for identifier in document_ids]
    if len(ids) < 2:
        raise CompareError("Für einen Vergleich werden mindestens zwei Dokumente benötigt.")
    rows: list[dict[str, str]] = []
    for document_id in ids:
        doc = library.get_document(document_id, database_path=database_path)
        if doc is None:
            raise CompareError(f"Dokument {document_id!r} wurde in der Bibliothek nicht gefunden.")
        rows.append(_row_from_document(doc))
    return rows


def matrix_to_markdown(rows: Sequence[dict[str, str]]) -> str:
    """Rendert die Matrix als Markdown-Tabelle."""
    header = "| " + " | ".join(MATRIX_COLUMNS) + " |"
    separator = "| " + " | ".join("---" for _ in MATRIX_COLUMNS) + " |"
    lines = [header, separator]
    for row in rows:
        cells = [
            str(row.get(column, _NOT_GIVEN)).replace("|", "\\|").replace("\n", " ")
            for column in MATRIX_COLUMNS
        ]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def synthesize(
    rows: Sequence[dict[str, str]],
    *,
    llm_call: LLMCall | None = None,
    model: str = "groq-free",
) -> str:
    """Optionale, klar als LLM-abgeleitet gekennzeichnete Quer-Synthese."""
    if model not in analysis.ALLOWED_MODELS:
        raise CompareError(
            f"Modell {model!r} ist nicht erlaubt (nur {sorted(analysis.ALLOWED_MODELS)})."
        )
    prompt = _SYNTHESIS_PROMPT.format(table=matrix_to_markdown(rows))
    return analysis._call_model(prompt, llm_call, model).strip()


def compare_documents(
    document_ids: Sequence[str] | None = None,
    *,
    database_path: object = None,
    synthesize_llm: bool = False,
    llm_call: LLMCall | None = None,
    model: str = "groq-free",
) -> dict[str, Any]:
    """Vergleicht gespeicherte Dokumente und liefert Matrix (+ optional Synthese)."""
    rows = build_matrix(document_ids, database_path=database_path)
    result: dict[str, Any] = {
        "status": "ok",
        "count": len(rows),
        "matrix": rows,
        "matrix_markdown": matrix_to_markdown(rows),
    }
    if synthesize_llm:
        result["synthesis"] = synthesize(rows, llm_call=llm_call, model=model)
        result["synthesis_source"] = "llm"
    return result


def compare_library_documents(
    document_ids: Sequence[str] | None = None,
    *,
    database_path: object = None,
) -> dict[str, Any]:
    """Compare saved library documents without invoking a model."""
    return compare_documents(
        document_ids,
        database_path=database_path,
        synthesize_llm=False,
    )
