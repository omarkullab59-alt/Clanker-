"""Embedding-Adapter (Maschinenraum): Texte -> Vektoren.

Nutzt das im Katalog (`config/machine_room.yaml`) als Embedding-Standard
gesetzte kleine Modell. **Lazy**: ``sentence_transformers`` wird erst beim
echten Aufruf importiert; fehlt die Bibliothek/das Modell, kommt
``EmbeddingUnavailable``. Der ``encoder`` ist injizierbar, damit Tests ohne
Gewichte/Netz laufen.
"""

from __future__ import annotations

import importlib.util

from scripts import machine_room


class EmbeddingUnavailable(RuntimeError):
    """sentence_transformers bzw. das Modell ist nicht verfuegbar."""


def available() -> bool:
    """True, wenn ``sentence_transformers`` importierbar ist (ohne es zu laden)."""
    try:
        return importlib.util.find_spec("sentence_transformers") is not None
    except (ImportError, ValueError):
        return False


def default_model() -> str | None:
    """Standard-Embedding-Modell aus dem Katalog (HF-Repo, sonst Name)."""
    entry = machine_room.default_for("embedding") or {}
    return entry.get("hf_repo") or entry.get("name")


def _real_encoder(model: str):
    if not available():
        raise EmbeddingUnavailable(
            "sentence_transformers fehlt – Modell nicht geladen. "
            "Auf dem Zielrechner installieren und Gewichte bereitstellen."
        )
    from sentence_transformers import SentenceTransformer

    st = SentenceTransformer(model)

    def encode(texts: list[str]):
        return st.encode(texts)

    return encode


def embed(texts: list[str], model: str | None = None, encoder=None) -> list[list[float]]:
    """Bettet Texte ein. ``encoder(texts) -> Sequenz von Vektoren`` ist injizierbar."""
    if not isinstance(texts, list):
        raise TypeError("texts muss eine Liste von Strings sein")
    if not texts:
        return []
    chosen = model or default_model()
    enc = encoder or _real_encoder(chosen)
    vectors = enc(texts)
    return [[float(x) for x in vec] for vec in vectors]
