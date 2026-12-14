"""Lokales generisches Gedächtnis mit deterministischer Vektorsuche."""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


class Embedder(Protocol):
    def embed(self, text: str) -> list[float]:
        """Wandelt Text deterministisch in einen Vektor um."""


class HashingEmbedder:
    """Offline-Embedder auf Basis von Bag-of-Words-Feature-Hashing."""

    def __init__(self, dimensions: int = 512) -> None:
        if dimensions < 1:
            raise ValueError("dimensions must be a positive integer")
        self.dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for token in re.findall(r"\w+", text.casefold(), flags=re.UNICODE):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:8], "big") % self.dimensions
            sign = 1.0 if digest[8] & 1 else -1.0
            vector[index] += sign
        return vector


@dataclass(frozen=True)
class MemoryMatch:
    topic: str
    text: str
    similarity: float


def _validate_vector(vector: list[float]) -> list[float]:
    validated = [float(value) for value in vector]
    if not all(math.isfinite(value) for value in validated):
        raise ValueError("embedding values must be finite numbers")
    return validated


def _initialize_database(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY,
            topic TEXT NOT NULL,
            text TEXT NOT NULL,
            vector TEXT NOT NULL
        )
        """
    )


def remember(
    db_path: str | Path,
    text: str,
    topic: str,
    embedder: Embedder,
) -> int:
    """Speichert Text, Topic und Vektor; gibt die Datenbank-ID zurück."""
    vector = _validate_vector(embedder.embed(text))
    with sqlite3.connect(db_path) as connection:
        _initialize_database(connection)
        cursor = connection.execute(
            "INSERT INTO memories (topic, text, vector) VALUES (?, ?, ?)",
            (topic, text, json.dumps(vector, ensure_ascii=False)),
        )
        return int(cursor.lastrowid)


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        raise ValueError("embedding dimensions do not match")
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return sum(a * b for a, b in zip(left, right, strict=True)) / (
        left_norm * right_norm
    )


def recall(
    db_path: str | Path,
    query: str,
    embedder: Embedder,
    k: int = 5,
) -> list[MemoryMatch]:
    """Gibt die ähnlichsten lokalen Einträge absteigend nach Ähnlichkeit zurück."""
    if k <= 0:
        return []

    query_vector = _validate_vector(embedder.embed(query))
    with sqlite3.connect(db_path) as connection:
        _initialize_database(connection)
        rows = connection.execute(
            "SELECT id, topic, text, vector FROM memories"
        ).fetchall()

    matches = [
        (
            _cosine_similarity(query_vector, json.loads(vector_json)),
            row_id,
            MemoryMatch(topic=topic, text=text, similarity=0.0),
        )
        for row_id, topic, text, vector_json in rows
    ]
    matches.sort(key=lambda item: (-item[0], item[1]))
    return [
        MemoryMatch(topic=match.topic, text=match.text, similarity=score)
        for score, _row_id, match in matches[:k]
    ]


def load_tree(directory: str | Path) -> list[tuple[str, str]]:
    """Liest Markdown-Dateien rekursiv als (relativer Topic, UTF-8-Text)."""
    root = Path(directory)
    if not root.is_dir():
        raise NotADirectoryError(root)
    loaded: list[tuple[str, str]] = []
    for path in sorted(root.rglob("*.md")):
        topic = path.relative_to(root).with_suffix("").as_posix()
        loaded.append((topic, path.read_text(encoding="utf-8")))
    return loaded


# Später kann hier ein lokaler oder providerbasierter Embedder angebunden werden.
# Implementierung und Netz-/Modellabhängigkeiten bleiben bewusst außerhalb dieses
# Offline-Kerns; HashingEmbedder bleibt als deterministischer Fallback verfügbar.
