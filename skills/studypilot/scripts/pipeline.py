#!/usr/bin/env python3
"""Lokale, kostenfreie StudyPilot-Pipeline mit austauschbarem Summarizer."""

import sys
from collections.abc import Callable, Iterable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import document
import flashcards
import studypilot_guard

Summarizer = Callable[[str], str]


def stub_summarizer(text: str) -> str:
    """Offline-Platzhalter; hier kann später ein freigegebener Summarizer folgen."""
    # TODO: Einen echten Summarizer nur nach expliziter Freigabe und Quellenprüfung anbinden.
    return text


def run_pipeline(
    path: str | Path,
    patterns_file: str | Path | Iterable[str | Path],
    summarizer: Summarizer = stub_summarizer,
) -> dict[str, object]:
    """Prüft eine Datei, extrahiert Text und erstellt unbestätigte Lernkarten."""
    source = Path(path)
    patterns = studypilot_guard.load_patterns(patterns_file)
    if studypilot_guard.is_protected(source.name, patterns):
        return {
            "status": "blocked",
            "message": "Datei durch StudyPilot-Schutzfilter blockiert.",
            "summary": "",
            "citation_status": "nicht_geprüft",
            "cards": [],
            "cards_tsv": "",
        }

    text = document.extract_text(source)
    summary = summarizer(text)
    citation_status = (
        "belegt" if studypilot_guard.has_citation(summary) else "unbestätigt"
    )
    cards = flashcards.text_to_cards(summary)
    return {
        "status": "ok",
        "message": "",
        "summary": summary,
        "citation_status": citation_status,
        "cards": cards,
        "cards_tsv": flashcards.cards_to_tsv(cards),
    }
