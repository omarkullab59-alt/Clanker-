#!/usr/bin/env python3
"""Lokale, kostenfreie StudyPilot-Pipeline mit austauschbarem Summarizer."""

import argparse
import json
import sys
from collections.abc import Callable, Iterable
from pathlib import Path

try:
    from skills.studypilot.scripts import (
        analysis,
        compare,
        document,
        flashcards,
        library,
        orientation,
        semantic_search,
        studypilot_guard,
    )
except ModuleNotFoundError:
    REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
    if str(REPOSITORY_ROOT) not in sys.path:
        sys.path.insert(0, str(REPOSITORY_ROOT))
    from skills.studypilot.scripts import (
        analysis,
        compare,
        document,
        flashcards,
        library,
        orientation,
        semantic_search,
        studypilot_guard,
    )

Summarizer = Callable[[str], str]
AnalysisLLM = Callable[[str], str]


def stub_summarizer(text: str) -> str:
    """Offline-Platzhalter; hier kann später ein freigegebener Summarizer folgen."""
    # TODO: Einen echten Summarizer nur nach expliziter Freigabe und Quellenprüfung anbinden.
    return text


def analyze_extracted_document(
    extracted: document.DocumentContent,
    llm_call: AnalysisLLM | None = None,
    model: str = "gemini-free",
) -> dict[str, object]:
    """Run the optional source-grounded analysis on already extracted pages."""
    return analysis.analyze_document(extracted, llm_call=llm_call, model=model)


def list_library_documents(
    limit: int = 100,
    library_path: str | Path | None = None,
) -> list[dict[str, object]]:
    """List saved StudyPilot documents."""
    return library.list_documents(limit=limit, database_path=library_path)


def get_library_document(
    document_id: str,
    library_path: str | Path | None = None,
) -> dict[str, object] | None:
    """Retrieve one saved document by its ID."""
    return library.get_document(document_id, database_path=library_path)


def search_library(
    query: str,
    limit: int = 20,
    library_path: str | Path | None = None,
) -> list[dict[str, object]]:
    """Search saved metadata, topics, authors, and page text."""
    return library.search_documents(
        query,
        limit=limit,
        database_path=library_path,
    )


def compare_library_documents(
    document_ids: Iterable[str] | None = None,
    library_path: str | Path | None = None,
    synthesize_llm: bool = False,
    llm_call: AnalysisLLM | None = None,
    model: str = "groq-free",
) -> dict[str, object]:
    """Vergleichsmatrix (+ optionale Synthese) über gespeicherte Dokumente."""
    ids = None if document_ids is None else list(document_ids)
    return compare.compare_documents(
        ids,
        database_path=library_path,
        synthesize_llm=synthesize_llm,
        llm_call=llm_call,
        model=model,
    )


def search_library_with_status(
    query: str,
    mode: str = "fulltext",
    limit: int = 20,
    library_path: str | Path | None = None,
    provider: str | None = None,
    embedder: semantic_search.Embedder | None = None,
) -> dict[str, object]:
    """Search the library with optional semantic/hybrid mode and FTS fallback."""
    return semantic_search.search(
        query,
        mode=mode,
        limit=limit,
        database_path=library_path,
        provider=provider,
        embedder=embedder,
    )


def run_pipeline(
    path: str | Path,
    patterns_file: str | Path | Iterable[str | Path] | None = None,
    summarizer: Summarizer = stub_summarizer,
    importance_hints: Iterable[str] = (),
    full_analysis: bool = False,
    analysis_model: str = "gemini-free",
    analysis_llm: AnalysisLLM | None = None,
    store_analysis: bool = False,
    library_path: str | Path | None = None,
    document_id: str | None = None,
    keywords: Iterable[str] = (),
    topics: Iterable[str] = (),
) -> dict[str, object]:
    """Prüft eine Datei, extrahiert Text und erstellt Lernkarten."""
    source = Path(path)
    if patterns_file is None:
        patterns_file = (
            Path(__file__).resolve().parents[1]
            / "config"
            / "protected_patterns.example.txt"
        )

    patterns = studypilot_guard.load_patterns(patterns_file)
    if studypilot_guard.is_protected(source.name, patterns):
        return {
            "status": "blocked",
            "message": "Datei durch StudyPilot-Schutzfilter blockiert.",
            "source": str(source),
            "summary": "",
            "citation_status": "nicht_geprüft",
            "cards": [],
            "cards_tsv": "",
            "prioritized_sections": [],
        }

    if not source.is_file():
        return {
            "status": "error",
            "message": f"Datei nicht gefunden: {source}",
            "source": str(source),
            "summary": "",
            "citation_status": "nicht_geprüft",
            "cards": [],
            "cards_tsv": "",
            "prioritized_sections": [],
        }

    extracted = document.extract_document(source)
    if extracted.error:
        return {
            "status": "error",
            "message": extracted.text,
            "source": str(source),
            "summary": "",
            "citation_status": "nicht_geprüft",
            "cards": [],
            "cards_tsv": "",
            "prioritized_sections": [],
        }
    text = extracted.text
    summary = summarizer(text)
    citation_status = (
        "zitat_vorhanden"
        if studypilot_guard.has_citation(summary)
        else "unbestätigt"
    )
    cards = flashcards.text_to_cards(summary)
    sections = [
        line.strip()
        for line in summary.splitlines()
        if line.strip()
    ]
    result: dict[str, object] = {
        "status": "ok",
        "message": "",
        "source": str(source),
        "summary": summary,
        "citation_status": citation_status,
        "cards": cards,
        "cards_tsv": flashcards.cards_to_tsv(cards),
        "prioritized_sections": orientation.prioritize_sections(
            sections,
            importance_hints,
        ),
    }
    if full_analysis:
        try:
            analysis_result = analyze_extracted_document(
                extracted,
                llm_call=analysis_llm,
                model=analysis_model,
            )
        except analysis.AnalysisError as exc:
            result["analysis_status"] = "error"
            result["analysis_error"] = str(exc)
        else:
            result["analysis_status"] = "ok"
            result["analysis"] = analysis_result
            result["analysis_markdown"] = analysis.to_markdown(analysis_result)
            if store_analysis:
                result["library_document_id"] = library.save_document(
                    analysis_result,
                    extracted,
                    model=analysis_model,
                    document_id=document_id,
                    keywords=keywords,
                    topics=topics,
                    database_path=library_path,
                )
    return result


def main() -> int:
    module_dir = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(
        description="Führt die kostenlose, offlinefähige StudyPilot-Pipeline aus."
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=str(module_dir / "examples" / "sample_lecture.md"),
    )
    parser.add_argument(
        "--patterns",
        nargs="+",
        default=[
            str(module_dir / "config" / "protected_patterns.example.txt")
        ],
    )
    parser.add_argument("--hints", nargs="*", default=[])
    parser.add_argument(
        "--full-analysis",
        action="store_true",
        help="Erstellt zusätzlich eine quellengestützte Literatur-Analyse.",
    )
    parser.add_argument(
        "--analysis-model",
        choices=sorted(analysis.ALLOWED_MODELS),
        default="gemini-free",
    )
    parser.add_argument(
        "--store-analysis",
        action="store_true",
        help="Speichert eine erfolgreiche Analyse lokal in data/.",
    )
    parser.add_argument(
        "--document-id",
        help="Optionale Dokument-ID zum Aktualisieren eines Bibliothekseintrags.",
    )
    parser.add_argument("--keywords", nargs="*", default=[])
    parser.add_argument("--topics", nargs="*", default=[])
    parser.add_argument(
        "--search-library",
        metavar="QUERY",
        help="Durchsucht die lokale Bibliothek statt ein Dokument zu verarbeiten.",
    )
    parser.add_argument(
        "--search-mode",
        choices=("fulltext", "semantic", "hybrid"),
        default="fulltext",
        help="Suchmodus; standardmäßig bleibt die FTS5-Volltextsuche aktiv.",
    )
    args = parser.parse_args()

    if args.search_library is not None:
        print(
            json.dumps(
                search_library_with_status(
                    args.search_library,
                    mode=args.search_mode,
                ),
                ensure_ascii=False,
            )
        )
        return 0

    result = run_pipeline(
        args.path,
        args.patterns,
        importance_hints=args.hints,
        full_analysis=args.full_analysis,
        analysis_model=args.analysis_model,
        store_analysis=args.store_analysis,
        document_id=args.document_id,
        keywords=args.keywords,
        topics=args.topics,
    )
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
