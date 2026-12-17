"""Reranker-Adapter (Maschinenraum): Kandidaten nach Relevanz sortieren.

Nutzt das Reranker-Standardmodell aus dem Katalog. **Lazy** und mit
injizierbarem ``scorer`` (Default: CrossEncoder aus ``sentence_transformers``).
"""

from __future__ import annotations

import importlib.util

from scripts import machine_room


class RerankerUnavailable(RuntimeError):
    """sentence_transformers bzw. das Reranker-Modell ist nicht verfuegbar."""


def available() -> bool:
    try:
        return importlib.util.find_spec("sentence_transformers") is not None
    except (ImportError, ValueError):
        return False


def default_model() -> str | None:
    entry = machine_room.default_for("reranker") or {}
    return entry.get("hf_repo") or entry.get("name")


def _real_scorer(model: str):
    if not available():
        raise RerankerUnavailable(
            "sentence_transformers fehlt – Reranker nicht geladen."
        )
    from sentence_transformers import CrossEncoder

    ce = CrossEncoder(model)

    def score(query: str, candidates: list[str]):
        return ce.predict([(query, c) for c in candidates])

    return score


def rerank(
    query: str,
    candidates: list[str],
    model: str | None = None,
    scorer=None,
) -> list[tuple[str, float]]:
    """Gibt (Kandidat, Score) absteigend sortiert zurueck.

    ``scorer(query, candidates) -> Sequenz von Scores`` ist injizierbar.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query darf nicht leer sein")
    if not isinstance(candidates, list):
        raise TypeError("candidates muss eine Liste sein")
    if not candidates:
        return []
    chosen = model or default_model()
    score = scorer or _real_scorer(chosen)
    scores = score(query, candidates)
    pairs = [(c, float(s)) for c, s in zip(candidates, scores, strict=True)]
    pairs.sort(key=lambda pair: pair[1], reverse=True)
    return pairs
