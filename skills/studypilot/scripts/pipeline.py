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
        document,
        flashcards,
        orientation,
        studypilot_guard,
    )
except ModuleNotFoundError:
    REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
    if str(REPOSITORY_ROOT) not in sys.path:
        sys.path.insert(0, str(REPOSITORY_ROOT))
    from skills.studypilot.scripts import (
        analysis,
        document,
        flashcards,
        orientation,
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


def run_pipeline(
    path: str | Path,
    patterns_file: str | Path | Iterable[str | Path] | None = None,
    summarizer: Summarizer = stub_summarizer,
    importance_hints: Iterable[str] = (),
    full_analysis: bool = False,
    analysis_model: str = "gemini-free",
    analysis_llm: AnalysisLLM | None = None,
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
    args = parser.parse_args()

    result = run_pipeline(
        args.path,
        args.patterns,
        importance_hints=args.hints,
        full_analysis=args.full_analysis,
        analysis_model=args.analysis_model,
    )
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
