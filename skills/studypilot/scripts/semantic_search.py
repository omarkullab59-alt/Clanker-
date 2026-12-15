"""Optionale lokale semantische und hybride StudyPilot-Suche."""

from __future__ import annotations

import json
import math
import os
import urllib.error
import urllib.request
from collections.abc import Sequence
from contextlib import closing
from pathlib import Path
from typing import Protocol

from skills.studypilot.scripts import library

GEMINI_EMBEDDING_MODEL = "gemini-embedding-free"
LOCAL_EMBEDDING_MODEL = "all-MiniLM-L6-v2"
_LITELLM_ERRORS = (
    urllib.error.URLError,
    TimeoutError,
    OSError,
    ValueError,
    KeyError,
    IndexError,
    TypeError,
)


class EmbeddingUnavailableError(RuntimeError):
    """The selected embedding provider cannot currently be used."""


class Embedder(Protocol):
    provider: str
    model: str

    def embed_many(self, texts: Sequence[str]) -> list[list[float]]:
        """Return one finite vector for each input text."""


def configured_provider() -> str:
    """Return the selected provider, defaulting to the optional local model."""
    provider = os.environ.get("EMBEDDINGS", "local").strip().casefold()
    if provider not in {"local", "gemini"}:
        raise EmbeddingUnavailableError(
            "EMBEDDINGS muss 'local' oder 'gemini' sein."
        )
    return provider


class SentenceTransformerEmbedder:
    """Lazily load the optional local sentence-transformers model."""

    provider = "local"
    model = LOCAL_EMBEDDING_MODEL

    def __init__(self) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise EmbeddingUnavailableError(
                "Lokale Embeddings nicht verfügbar: "
                "sentence-transformers fehlt (requirements-optional.txt)."
            ) from exc

        model_cache = library.default_database_path().parent / "studypilot-models"
        try:
            self._model = SentenceTransformer(
                self.model,
                cache_folder=str(model_cache),
            )
        except Exception as exc:
            raise EmbeddingUnavailableError(
                f"Lokales Embedding-Modell {self.model} konnte nicht geladen werden: "
                f"{exc}"
            ) from exc

    def embed_many(self, texts: Sequence[str]) -> list[list[float]]:
        try:
            vectors = self._model.encode(
                list(texts),
                convert_to_numpy=True,
                normalize_embeddings=True,
            )
        except Exception as exc:
            raise EmbeddingUnavailableError(
                f"Lokale Embeddings konnten nicht erstellt werden: {exc}"
            ) from exc
        return _validated_vectors(vectors.tolist())


class GeminiEmbedder:
    """Use the existing local LiteLLM router and Gemini-free embedding alias."""

    provider = "gemini"
    model = GEMINI_EMBEDDING_MODEL

    def embed_many(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        key = os.environ.get("LITELLM_MASTER_KEY") or os.environ.get(
            "CLANKER_LLM_KEY"
        )
        if not key:
            raise EmbeddingUnavailableError(
                "Gemini-Embeddings nicht verfügbar: kein LiteLLM-Key gesetzt "
                "(LITELLM_MASTER_KEY oder CLANKER_LLM_KEY)."
            )

        base_url = os.environ.get(
            "CLANKER_LLM_BASE", "http://127.0.0.1:4000/v1"
        ).rstrip("/")
        body = json.dumps(
            {"model": self.model, "input": list(texts)}
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{base_url}/embeddings",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=60.0) as response:
                payload = json.loads(response.read().decode("utf-8"))
            data = sorted(payload["data"], key=lambda item: item["index"])
            vectors = _validated_vectors(
                [item["embedding"] for item in data]
            )
        except _LITELLM_ERRORS as exc:
            raise EmbeddingUnavailableError(
                f"Gemini-Embeddings über LiteLLM nicht verfügbar: {exc}"
            ) from exc
        if len(vectors) != len(texts):
            raise EmbeddingUnavailableError(
                "LiteLLM lieferte nicht für jeden Text ein Embedding."
            )
        return vectors


def _validated_vectors(vectors: Sequence[Sequence[float]]) -> list[list[float]]:
    result = []
    dimension = None
    for vector in vectors:
        values = [float(value) for value in vector]
        if not values or not all(math.isfinite(value) for value in values):
            raise ValueError("Embedding muss aus endlichen Zahlen bestehen.")
        if dimension is None:
            dimension = len(values)
        elif len(values) != dimension:
            raise ValueError("Embedding-Vektoren haben unterschiedliche Dimensionen.")
        result.append(values)
    return result


def create_embedder(provider: str | None = None) -> Embedder:
    """Create the configured provider without importing optional ML packages."""
    selected = configured_provider() if provider is None else provider
    if selected == "local":
        return SentenceTransformerEmbedder()
    if selected == "gemini":
        return GeminiEmbedder()
    raise EmbeddingUnavailableError(
        "EMBEDDINGS muss 'local' oder 'gemini' sein."
    )


def _cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right):
        raise ValueError("Embedding-Dimensionen stimmen nicht überein.")
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return sum(a * b for a, b in zip(left, right, strict=True)) / (
        left_norm * right_norm
    )


def _index_missing_chunks(
    database_path: str | Path | None,
    embedder: Embedder,
) -> None:
    with closing(library._connect(database_path)) as connection:
        chunks = connection.execute(
            """
            SELECT c.document_id, c.chunk_index, c.text
            FROM document_chunks AS c
            LEFT JOIN document_embeddings AS e
              ON e.document_id = c.document_id
             AND e.chunk_index = c.chunk_index
             AND e.provider = ?
             AND e.model = ?
            WHERE e.document_id IS NULL
            ORDER BY c.document_id, c.chunk_index
            """,
            (embedder.provider, embedder.model),
        ).fetchall()
    for offset in range(0, len(chunks), 32):
        batch = chunks[offset : offset + 32]
        vectors = _validated_vectors(
            embedder.embed_many([chunk["text"] for chunk in batch])
        )
        if len(vectors) != len(batch):
            raise ValueError("Embedder lieferte nicht für jeden Chunk einen Vektor.")
        with closing(library._connect(database_path)) as connection, connection:
            connection.executemany(
                """
                INSERT INTO document_embeddings
                    (provider, model, document_id, chunk_index, vector_json)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(provider, model, document_id, chunk_index)
                DO UPDATE SET vector_json = excluded.vector_json
                """,
                [
                    (
                        embedder.provider,
                        embedder.model,
                        chunk["document_id"],
                        chunk["chunk_index"],
                        json.dumps(vector, separators=(",", ":")),
                    )
                    for chunk, vector in zip(batch, vectors, strict=True)
                ],
            )


def _semantic_results(
    query: str,
    limit: int,
    database_path: str | Path | None,
    embedder: Embedder,
) -> list[dict[str, object]]:
    _index_missing_chunks(database_path, embedder)
    query_vectors = _validated_vectors(embedder.embed_many([query]))
    if len(query_vectors) != 1:
        raise ValueError("Embedder lieferte kein einzelnes Query-Embedding.")
    query_vector = query_vectors[0]
    with closing(library._connect(database_path)) as connection:
        rows = connection.execute(
            """
            SELECT e.document_id, c.page_number, d.title, d.authors, d.year,
                   c.text, e.vector_json
            FROM document_embeddings AS e
            JOIN document_chunks AS c
              ON c.document_id = e.document_id
             AND c.chunk_index = e.chunk_index
            JOIN documents AS d ON d.document_id = c.document_id
            WHERE e.provider = ? AND e.model = ?
            """,
            (embedder.provider, embedder.model),
        ).fetchall()

    scored = []
    for row in rows:
        score = _cosine_similarity(query_vector, json.loads(row["vector_json"]))
        result = {
            "document_id": row["document_id"],
            "page_number": row["page_number"],
            "title": row["title"],
            "authors": row["authors"],
            "year": row["year"],
            "snippet": row["text"][:240],
            "similarity": score,
        }
        scored.append((score, row["document_id"], row["page_number"], result))
    scored.sort(
        key=lambda item: (
            -item[0],
            item[1],
            item[2] if item[2] is not None else -1,
        )
    )
    return [result for _score, _doc_id, _page, result in scored[:limit]]


def _hybrid_results(
    query: str,
    limit: int,
    database_path: str | Path | None,
    embedder: Embedder,
) -> list[dict[str, object]]:
    candidates = max(limit * 3, limit)
    fulltext = library.search_documents(
        query,
        limit=candidates,
        database_path=database_path,
    )
    semantic = _semantic_results(query, candidates, database_path, embedder)
    fused: dict[tuple[str, int | None], dict[str, object]] = {}
    reciprocal_rank_constant = 60

    for rank, result in enumerate(fulltext, start=1):
        key = (str(result["document_id"]), result["page_number"])
        fused[key] = {
            **result,
            "fulltext_rank": rank,
            "semantic_similarity": None,
            "hybrid_score": 1 / (reciprocal_rank_constant + rank),
        }
    for rank, result in enumerate(semantic, start=1):
        key = (str(result["document_id"]), result["page_number"])
        existing = fused.get(key)
        if existing is None:
            fused[key] = {
                **result,
                "fulltext_rank": None,
                "semantic_similarity": result["similarity"],
                "hybrid_score": 1 / (reciprocal_rank_constant + rank),
            }
        else:
            existing["semantic_similarity"] = result["similarity"]
            existing["hybrid_score"] = (
                float(existing["hybrid_score"])
                + 1 / (reciprocal_rank_constant + rank)
            )
            if not existing.get("snippet"):
                existing["snippet"] = result["snippet"]
    return sorted(
        fused.values(),
        key=lambda result: (
            -float(result["hybrid_score"]),
            str(result["document_id"]),
            result["page_number"]
            if result["page_number"] is not None
            else -1,
        ),
    )[:limit]


def search(
    query: str,
    *,
    mode: str = "fulltext",
    limit: int = 20,
    database_path: str | Path | None = None,
    provider: str | None = None,
    embedder: Embedder | None = None,
) -> dict[str, object]:
    """Search the library and transparently fall back to FTS5 when needed."""
    if mode not in {"fulltext", "semantic", "hybrid"}:
        raise ValueError("mode muss 'fulltext', 'semantic' oder 'hybrid' sein.")
    if limit < 1:
        raise ValueError("limit muss mindestens 1 sein.")
    if mode == "fulltext":
        return {
            "status": "ok",
            "requested_mode": mode,
            "mode": "fulltext",
            "provider": None,
            "message": "",
            "results": library.search_documents(
                query,
                limit=limit,
                database_path=database_path,
            ),
        }
    if not query.strip():
        return {
            "status": "ok",
            "requested_mode": mode,
            "mode": mode,
            "provider": provider,
            "message": "",
            "results": [],
        }

    try:
        selected_provider = provider or configured_provider()
        selected_embedder = embedder or create_embedder(selected_provider)
        if selected_embedder.provider != selected_provider:
            raise EmbeddingUnavailableError(
                "Der konfigurierte Provider stimmt nicht mit dem Embedder überein."
            )
        results = (
            _semantic_results(
                query,
                limit,
                database_path,
                selected_embedder,
            )
            if mode == "semantic"
            else _hybrid_results(
                query,
                limit,
                database_path,
                selected_embedder,
            )
        )
    except EmbeddingUnavailableError as exc:
        return _fulltext_fallback(query, mode, limit, database_path, provider, str(exc))
    except ValueError as exc:
        return _fulltext_fallback(
            query,
            mode,
            limit,
            database_path,
            provider,
            f"Embedding konnte nicht verarbeitet werden: {exc}",
        )
    return {
        "status": "ok",
        "requested_mode": mode,
        "mode": mode,
        "provider": selected_embedder.provider,
        "message": "",
        "results": results,
    }


def _fulltext_fallback(
    query: str,
    requested_mode: str,
    limit: int,
    database_path: str | Path | None,
    provider: str | None,
    reason: str,
) -> dict[str, object]:
    return {
        "status": "fallback",
        "requested_mode": requested_mode,
        "mode": "fulltext",
        "provider": provider or os.environ.get("EMBEDDINGS", "local"),
        "message": f"{reason} Volltextsuche (FTS5) wurde stattdessen verwendet.",
        "results": library.search_documents(
            query,
            limit=limit,
            database_path=database_path,
        ),
    }
