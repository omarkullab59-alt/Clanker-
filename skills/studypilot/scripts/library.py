"""Lokale SQLite-Bibliothek mit seitenbezogener FTS5-Suche."""

from __future__ import annotations

import json
import re
import sqlite3
import uuid
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from skills.studypilot.scripts.document import DocumentContent, chunk_document

MISSING = "Nicht angegeben"
_BIBLIOGRAPHIC_FIELDS = (
    "title",
    "authors",
    "year",
    "publication",
    "publisher",
    "volume_issue",
    "pages",
    "doi_or_url",
)


def default_database_path() -> Path:
    """Return the ignored, repository-local database path."""
    return Path(__file__).resolve().parents[3] / "data" / "studypilot-library.sqlite3"


def _connect(database_path: str | Path | None) -> sqlite3.Connection:
    path = Path(database_path) if database_path is not None else default_database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS documents (
            document_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            authors TEXT NOT NULL,
            year TEXT NOT NULL,
            publication TEXT NOT NULL,
            publisher TEXT NOT NULL,
            volume_issue TEXT NOT NULL,
            pages TEXT NOT NULL,
            doi_or_url TEXT NOT NULL,
            keywords_json TEXT NOT NULL,
            topics_json TEXT NOT NULL,
            analysis_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS document_chunks (
            chunk_id INTEGER PRIMARY KEY,
            document_id TEXT NOT NULL REFERENCES documents(document_id)
                ON DELETE CASCADE,
            chunk_index INTEGER NOT NULL,
            page_number INTEGER,
            text TEXT NOT NULL,
            UNIQUE(document_id, chunk_index)
        );
        CREATE TABLE IF NOT EXISTS document_embeddings (
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            document_id TEXT NOT NULL,
            chunk_index INTEGER NOT NULL,
            vector_json TEXT NOT NULL,
            PRIMARY KEY(provider, model, document_id, chunk_index),
            FOREIGN KEY(document_id, chunk_index)
                REFERENCES document_chunks(document_id, chunk_index)
                ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS analysis_history (
            history_id INTEGER PRIMARY KEY,
            document_id TEXT NOT NULL REFERENCES documents(document_id)
                ON DELETE CASCADE,
            analyzed_at TEXT NOT NULL,
            model TEXT NOT NULL,
            analysis_json TEXT NOT NULL
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(
            document_id UNINDEXED,
            page_number UNINDEXED,
            title,
            authors,
            topics,
            content,
            tokenize = 'unicode61 remove_diacritics 2'
        );
        """
    )
    return connection


def _connect_readonly(
    database_path: str | Path | None,
) -> sqlite3.Connection | None:
    """Open an existing library without creating files or schema objects."""
    path = Path(database_path) if database_path is not None else default_database_path()
    if not path.is_file():
        return None
    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
    )
    connection.row_factory = sqlite3.Row
    return connection


def _clean_terms(values: object) -> list[str]:
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, (list, tuple, set)):
        return []
    terms = []
    seen = set()
    for value in values:
        if not isinstance(value, str):
            continue
        term = value.strip()
        identity = term.casefold()
        if term and identity not in seen:
            terms.append(term)
            seen.add(identity)
    return terms


def _metadata(analysis: dict[str, Any]) -> dict[str, str]:
    raw = analysis.get("bibliographic_information", {})
    if not isinstance(raw, dict):
        raw = {}
    metadata = {}
    for field in _BIBLIOGRAPHIC_FIELDS:
        value = raw.get(field)
        metadata[field] = value.strip() or MISSING if isinstance(value, str) else MISSING
    return metadata


def save_document(
    analysis: dict[str, Any],
    source: DocumentContent,
    model: str,
    document_id: str | None = None,
    keywords: object = (),
    topics: object = (),
    database_path: str | Path | None = None,
) -> str:
    """Insert or update one analyzed document and append its analysis history."""
    if not isinstance(analysis, dict):
        raise TypeError("analysis muss ein JSON-Objekt sein.")
    if not isinstance(source, DocumentContent):
        raise TypeError("source muss ein DocumentContent sein.")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("model darf nicht leer sein.")
    identifier = str(uuid.uuid4()) if document_id is None else document_id
    if not isinstance(identifier, str) or not identifier.strip():
        raise ValueError("document_id darf nicht leer sein.")

    terms = _clean_terms(keywords or analysis.get("keywords", []))
    topic_terms = _clean_terms(topics or analysis.get("topics", []))
    all_topics = _clean_terms([*terms, *topic_terms])
    metadata = _metadata(analysis)
    serialized_analysis = json.dumps(analysis, ensure_ascii=False, sort_keys=True)
    timestamp = datetime.now(UTC).isoformat()
    chunks = []
    for page in source.pages:
        chunks.extend(
            (page.page_number, chunk.text)
            for chunk in chunk_document((page,))
        )

    with closing(_connect(database_path)) as connection, connection:
        existing = connection.execute(
            "SELECT created_at FROM documents WHERE document_id = ?",
            (identifier,),
        ).fetchone()
        created_at = existing["created_at"] if existing else timestamp
        values = (
            identifier,
            *(metadata[field] for field in _BIBLIOGRAPHIC_FIELDS),
            json.dumps(terms, ensure_ascii=False),
            json.dumps(topic_terms, ensure_ascii=False),
            serialized_analysis,
            created_at,
            timestamp,
        )
        connection.execute(
            """
            INSERT INTO documents (
                document_id, title, authors, year, publication, publisher,
                volume_issue, pages, doi_or_url, keywords_json, topics_json,
                analysis_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(document_id) DO UPDATE SET
                title = excluded.title,
                authors = excluded.authors,
                year = excluded.year,
                publication = excluded.publication,
                publisher = excluded.publisher,
                volume_issue = excluded.volume_issue,
                pages = excluded.pages,
                doi_or_url = excluded.doi_or_url,
                keywords_json = excluded.keywords_json,
                topics_json = excluded.topics_json,
                analysis_json = excluded.analysis_json,
                updated_at = excluded.updated_at
            """,
            values,
        )
        connection.execute(
            "DELETE FROM search_index WHERE document_id = ?", (identifier,)
        )
        connection.execute(
            "DELETE FROM document_chunks WHERE document_id = ?", (identifier,)
        )
        for index, (page_number, text) in enumerate(chunks):
            cursor = connection.execute(
                """
                INSERT INTO document_chunks
                    (document_id, chunk_index, page_number, text)
                VALUES (?, ?, ?, ?)
                """,
                (identifier, index, page_number, text),
            )
            connection.execute(
                """
                INSERT INTO search_index
                    (rowid, document_id, page_number, title, authors, topics, content)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cursor.lastrowid,
                    identifier,
                    str(page_number or ""),
                    metadata["title"],
                    metadata["authors"],
                    " ".join(all_topics),
                    text,
                ),
            )
        if not chunks:
            connection.execute(
                """
                INSERT INTO search_index
                    (document_id, page_number, title, authors, topics, content)
                VALUES (?, '', ?, ?, ?, '')
                """,
                (identifier, metadata["title"], metadata["authors"], " ".join(all_topics)),
            )
        connection.execute(
            """
            INSERT INTO analysis_history
                (document_id, analyzed_at, model, analysis_json)
            VALUES (?, ?, ?, ?)
            """,
            (identifier, timestamp, model.strip(), serialized_analysis),
        )
    return identifier


def get_document(
    document_id: str,
    database_path: str | Path | None = None,
) -> dict[str, Any] | None:
    """Return metadata, full analysis, source chunks, and analysis history."""
    connection = _connect_readonly(database_path)
    if connection is None:
        return None
    with closing(connection):
        row = connection.execute(
            "SELECT * FROM documents WHERE document_id = ?", (document_id,)
        ).fetchone()
        if row is None:
            return None
        result = dict(row)
        result["keywords"] = json.loads(result.pop("keywords_json"))
        result["topics"] = json.loads(result.pop("topics_json"))
        result["analysis"] = json.loads(result.pop("analysis_json"))
        result["chunks"] = [
            dict(chunk)
            for chunk in connection.execute(
                """
                SELECT chunk_index, page_number, text FROM document_chunks
                WHERE document_id = ? ORDER BY chunk_index
                """,
                (document_id,),
            )
        ]
        result["analysis_history"] = [
            {
                **dict(history),
                "analysis": json.loads(history["analysis_json"]),
            }
            for history in connection.execute(
                """
                SELECT analyzed_at, model, analysis_json FROM analysis_history
                WHERE document_id = ? ORDER BY history_id
                """,
                (document_id,),
            )
        ]
        return result


def list_documents(
    limit: int = 100,
    database_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """List document metadata without loading full analyses or page text."""
    if limit < 1:
        raise ValueError("limit muss mindestens 1 sein.")
    connection = _connect_readonly(database_path)
    if connection is None:
        return []
    with closing(connection):
        rows = connection.execute(
            """
            SELECT document_id, title, authors, year, publication,
                   keywords_json, topics_json, created_at, updated_at
            FROM documents ORDER BY updated_at DESC LIMIT ?
            """,
            (limit,),
        )
        return [
            {
                **{
                    key: row[key]
                    for key in (
                        "document_id",
                        "title",
                        "authors",
                        "year",
                        "publication",
                        "created_at",
                        "updated_at",
                    )
                },
                "keywords": json.loads(row["keywords_json"]),
                "topics": json.loads(row["topics_json"]),
            }
            for row in rows
        ]


def search_documents(
    query: str,
    limit: int = 20,
    database_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Search title, author, topic, and page text with FTS5."""
    if limit < 1:
        raise ValueError("limit muss mindestens 1 sein.")
    terms = re.findall(r"\w+", query, flags=re.UNICODE)
    if not terms:
        return []
    match_query = " AND ".join(f'"{term}"' for term in terms)
    connection = _connect_readonly(database_path)
    if connection is None:
        return []
    with closing(connection):
        rows = connection.execute(
            """
            SELECT search_index.document_id, search_index.page_number,
                   documents.title, documents.authors, documents.year,
                   snippet(search_index, 5, '[', ']', '…', 18) AS snippet
            FROM search_index
            JOIN documents ON documents.document_id = search_index.document_id
            WHERE search_index MATCH ?
            ORDER BY bm25(search_index), documents.document_id,
                     search_index.page_number
            LIMIT ?
            """,
            (match_query, limit),
        )
        results = []
        for row in rows:
            result = dict(row)
            page = result.pop("page_number")
            result["page_number"] = int(page) if page else None
            results.append(result)
        return results
