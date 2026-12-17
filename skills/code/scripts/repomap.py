"""Repo-Map fuer Clanker.

Baut einen kompakten Symbol-Index eines Repos, damit der Code-Agent bei grossen
Projekten nur die RELEVANTEN Dateien sieht statt das ganze Repo. Das ist der
groesste Hebel fuer komplexes Coding: weniger Tokens, bessere Lokalisierung.

Reines stdlib: ``ast`` fuer Python, Regex fuer JavaScript/Bash/C. Datei-Zugriff
ist ueber ``reader``/``lister`` injizierbar, damit Tests ohne echtes Dateisystem
laufen. Liest nur, schreibt nichts – kein Gate noetig.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from pathlib import Path

# Endung -> Sprache. Bewusst klein gehalten.
_EXT_LANG = {
    ".py": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".ts": "javascript",
    ".sh": "bash",
    ".bash": "bash",
    ".c": "c",
    ".h": "c",
}

# Verzeichnisse, die nie in die Map gehoeren.
_IGNORE_DIRS = {
    ".git",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    "dist",
    "build",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "site-packages",
}

_MAX_FILE_BYTES = 200_000  # groessere Dateien werden uebersprungen

# Regex-Symbolerkennung fuer Nicht-Python-Sprachen.
_SYMBOL_PATTERNS = {
    "javascript": [
        re.compile(r"\bfunction\s+([A-Za-z_$][\w$]*)"),
        re.compile(r"\bclass\s+([A-Za-z_$][\w$]*)"),
        re.compile(r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\(?[^=]*=>"),
        re.compile(r"\bexport\s+(?:default\s+)?(?:function|class)\s+([A-Za-z_$][\w$]*)"),
    ],
    "bash": [
        re.compile(r"^\s*(?:function\s+)?([A-Za-z_][\w-]*)\s*\(\s*\)\s*\{", re.MULTILINE),
    ],
    "c": [
        re.compile(r"^[A-Za-z_][\w\s\*]*?\b([A-Za-z_]\w*)\s*\([^;{]*\)\s*\{", re.MULTILINE),
    ],
}


@dataclass
class FileEntry:
    path: str
    language: str
    symbols: list[str] = field(default_factory=list)
    score: float = 0.0

    def to_dict(self) -> dict:
        return {
            "path": self.path,
            "language": self.language,
            "symbols": self.symbols,
            "score": round(self.score, 2),
        }


def language_for(path: str) -> str | None:
    """Sprache anhand der Dateiendung, oder None wenn unbekannt."""
    return _EXT_LANG.get(Path(path).suffix.lower())


def extract_symbols(code: str, language: str) -> list[str]:
    """Holt definierte Symbolnamen (Funktionen/Klassen) aus dem Code."""
    if not isinstance(code, str):
        raise TypeError("code muss ein String sein")
    names: list[str] = []
    if language == "python":
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.append(node.name)
        return _dedupe(names)
    for pattern in _SYMBOL_PATTERNS.get(language, []):
        for match in pattern.finditer(code):
            names.append(match.group(1))
    return _dedupe(names)


def _dedupe(items: list[str]) -> list[str]:
    seen: dict[str, None] = {}
    for item in items:
        if item and item not in seen:
            seen[item] = None
    return list(seen)


def _default_lister(root: str) -> list[str]:
    base = Path(root)
    out: list[str] = []
    for path in base.rglob("*"):
        if not path.is_file():
            continue
        if any(part in _IGNORE_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in _EXT_LANG:
            continue
        out.append(str(path.relative_to(base)))
    return sorted(out)


def _default_reader(root: str, rel: str) -> str:
    full = Path(root) / rel
    try:
        if full.stat().st_size > _MAX_FILE_BYTES:
            return ""
        return full.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _query_tokens(query: str) -> list[str]:
    return [t for t in re.split(r"[^\w]+", query.lower()) if len(t) > 1]


def build_repo_map(
    root: str,
    query: str = "",
    reader=None,
    lister=None,
    max_files: int = 40,
) -> dict:
    """Baut einen gerankten Symbol-Index des Repos.

    Ranking je Datei: Anzahl Symbole + 2x Quer-Referenzen (wie oft die Symbole
    dieser Datei in ANDEREN Dateien vorkommen) + 5x Query-Treffer (Query-Tokens
    in Pfad oder Symbolnamen). ``reader(root, rel)`` und ``lister(root)`` sind
    injizierbar. Rueckgabe enthaelt die Top-``max_files`` als Liste und einen
    kompakten ``map_text``.
    """
    read = reader or _default_reader
    lst = lister or _default_lister
    rels = lst(root)

    entries: list[FileEntry] = []
    code_by_rel: dict[str, str] = {}
    for rel in rels:
        language = language_for(rel)
        if language is None:
            continue
        code = read(root, rel) or ""
        code_by_rel[rel] = code
        entries.append(FileEntry(path=rel, language=language, symbols=extract_symbols(code, language)))

    # Quer-Referenzen: wie oft taucht ein Symbol in anderen Dateien auf.
    all_code = "\n".join(code_by_rel.values())
    tokens = _query_tokens(query)
    for entry in entries:
        own = code_by_rel.get(entry.path, "")
        cross = 0
        for sym in entry.symbols:
            total = all_code.count(sym)
            here = own.count(sym)
            cross += max(0, total - here)
        q_hits = 0
        hay = (entry.path + " " + " ".join(entry.symbols)).lower()
        for tok in tokens:
            if tok in hay:
                q_hits += 1
        entry.score = len(entry.symbols) + 2 * cross + 5 * q_hits

    entries.sort(key=lambda e: (-e.score, e.path))
    top = entries[:max_files]

    lines = []
    for entry in top:
        syms = ", ".join(entry.symbols[:12])
        if len(entry.symbols) > 12:
            syms += ", …"
        lines.append(f"{entry.path}  [{entry.language}]" + (f"\n    {syms}" if syms else ""))

    return {
        "root": root,
        "file_count": len(entries),
        "shown": len(top),
        "files": [e.to_dict() for e in top],
        "map_text": "\n".join(lines),
    }
