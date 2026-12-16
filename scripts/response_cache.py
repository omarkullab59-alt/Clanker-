"""Antwort-Cache (SQLite) gegen Token-Fresser.

Identische LLM-Anfragen werden sofort und ohne Tokens aus dem Cache beantwortet.
Schlüssel = SHA-256 aus (model, system_prompt, message). Einträge haben einen
Zeitstempel und eine TTL (Standard 24 h). Leere/fehlgeschlagene Antworten werden
nicht gecacht. Injizierbar (``db_path``, ``now``) → Tests laufen offline.
"""

from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path
from time import time as _now

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data" / "response_cache.sqlite3"
DEFAULT_TTL_SECONDS = 24 * 60 * 60


def make_key(model: str | None, system_prompt: str | None, message: str | None) -> str:
    raw = "\x1f".join([model or "", system_prompt or "", message or ""])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _connect(db_path: str | Path | None) -> sqlite3.Connection:
    path = Path(db_path if db_path is not None else DEFAULT_DB)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.execute(
        "CREATE TABLE IF NOT EXISTS responses ("
        "key TEXT PRIMARY KEY, reply TEXT NOT NULL, created REAL NOT NULL)"
    )
    return conn


def lookup(
    model: str | None,
    system_prompt: str | None,
    message: str | None,
    *,
    db_path: str | Path | None = None,
    ttl_seconds: float | None = DEFAULT_TTL_SECONDS,
    now: float | None = None,
) -> str | None:
    """Gibt die gecachte Antwort zurück oder ``None`` (Miss oder abgelaufen)."""
    current = _now() if now is None else now
    key = make_key(model, system_prompt, message)
    conn = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT reply, created FROM responses WHERE key = ?", (key,)
        ).fetchone()
    finally:
        conn.close()
    if row is None:
        return None
    reply, created = row
    if ttl_seconds is not None and current - created > ttl_seconds:
        return None
    return reply


def store(
    model: str | None,
    system_prompt: str | None,
    message: str | None,
    reply: str,
    *,
    db_path: str | Path | None = None,
    now: float | None = None,
) -> bool:
    """Legt eine Antwort ab. Leere/leerzeichen-Antworten werden NICHT gecacht."""
    if not reply or not str(reply).strip():
        return False
    current = _now() if now is None else now
    key = make_key(model, system_prompt, message)
    conn = _connect(db_path)
    try:
        conn.execute(
            "INSERT OR REPLACE INTO responses (key, reply, created) VALUES (?, ?, ?)",
            (key, str(reply), current),
        )
        conn.commit()
    finally:
        conn.close()
    return True


def clear(*, db_path: str | Path | None = None) -> None:
    conn = _connect(db_path)
    try:
        conn.execute("DELETE FROM responses")
        conn.commit()
    finally:
        conn.close()
