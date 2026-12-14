#!/usr/bin/env python3
"""Reine Priorisierung von Abschnittslisten für StudyPilot."""

from collections.abc import Iterable


def prioritize_sections(
    sections: Iterable[str],
    importance_hints: Iterable[str],
) -> list[str]:
    """Sortiert Abschnitte nach Treffer mit Wichtigkeits-Hinweisen.

    Die Funktion ist deterministisch und ändert die Eingaben nicht:
    Mehr Treffer erscheinen zuerst, bei gleicher Punktzahl bleibt die
    Reihenfolge der Eingabe erhalten.
    """
    normalized_hints = [
        hint.strip().casefold()
        for hint in importance_hints
        if hint.strip()
    ]
    scored: list[tuple[int, int, str]] = []

    for index, section in enumerate(sections):
        normalized = section.strip()
        if not normalized:
            continue
        haystack = normalized.casefold()
        score = sum(haystack.count(hint) for hint in normalized_hints)
        scored.append((score, index, normalized))

    scored.sort(key=lambda item: (-item[0], item[1]))
    return [section for _score, _index, section in scored]
