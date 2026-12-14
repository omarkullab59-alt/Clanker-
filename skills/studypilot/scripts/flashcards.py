#!/usr/bin/env python3
"""Deterministische, KI-freie Flashcard-Helfer."""

import re
from collections.abc import Iterable


def text_to_cards(text: str) -> list[tuple[str, str]]:
    """Erstellt Karten aus Zeilen im Format ``Begriff: Erklärung``."""
    cards: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    for raw_line in text.splitlines():
        line = re.sub(r"^\s*(?:[-*]\s+|\d+[.)]\s+)", "", raw_line).strip()
        if ":" not in line:
            continue
        term, definition = (part.strip() for part in line.split(":", 1))
        if not term or not definition:
            continue

        card = (f"Was bedeutet {term}?", definition)
        key = tuple(part.casefold() for part in card)
        if key not in seen:
            seen.add(key)
            cards.append(card)

    return cards


def cards_to_tsv(cards: Iterable[tuple[str, str]]) -> str:
    """Serialisiert Karten als UTF-8-kompatiblen TSV-Text ohne Header."""
    rows = []
    for question, answer in cards:
        clean_question = re.sub(r"[\t\r\n]+", " ", question).strip()
        clean_answer = re.sub(r"[\t\r\n]+", " ", answer).strip()
        rows.append(f"{clean_question}\t{clean_answer}")
    return "\n".join(rows)
