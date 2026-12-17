"""Klassifikator-Adapter (Maschinenraum): Text einem Label zuordnen.

Few-Shot/Zero-Shot ueber Embedding-Aehnlichkeit (Kosinus) – kein eigenes
trainiertes Modell noetig. Nutzt standardmaessig den Embedding-Adapter; der
``embedder`` ist injizierbar, damit Tests ohne Gewichte laufen.
"""

from __future__ import annotations

from math import sqrt

from scripts import embedding_adapter


def _cosine(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        raise ValueError("Vektoren verschiedener Laenge")
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = sqrt(sum(x * x for x in a))
    nb = sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def classify(text: str, labels: list[str], embedder=None) -> dict[str, float]:
    """Gibt je Label eine Aehnlichkeit (0..1-nah) zum Text.

    ``embedder(texts) -> Liste von Vektoren`` ist injizierbar (Default:
    ``embedding_adapter.embed``).
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text darf nicht leer sein")
    if not isinstance(labels, list) or not labels:
        raise ValueError("labels darf nicht leer sein")
    emb = embedder or embedding_adapter.embed
    vectors = emb([text, *labels])
    if len(vectors) != len(labels) + 1:
        raise ValueError("Embedder lieferte unerwartete Anzahl Vektoren")
    text_vec = vectors[0]
    return {label: _cosine(text_vec, vectors[i + 1]) for i, label in enumerate(labels)}


def best_label(text: str, labels: list[str], embedder=None) -> str:
    """Bequemlichkeit: das Label mit der hoechsten Aehnlichkeit."""
    scores = classify(text, labels, embedder=embedder)
    return max(scores, key=scores.get)
