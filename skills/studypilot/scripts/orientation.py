#!/usr/bin/env python3
"""Reine Priorisierung von Abschnittslisten für StudyPilot."""

import argparse
import json
import sys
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


def main() -> int:
    parser = argparse.ArgumentParser(description="Priorisiert Abschnittslisten offline.")
    parser.add_argument("sections", nargs="*")
    parser.add_argument("--hints", nargs="*", default=[])
    parser.add_argument("--stdin-json", action="store_true")
    args = parser.parse_args()

    sections = args.sections
    hints = args.hints
    if args.stdin_json:
        payload = json.load(sys.stdin)
        sections = payload.get("sections", [])
        hints = payload.get("importance_hints", [])
    print(
        json.dumps(
            {"sections": prioritize_sections(sections, hints)},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
