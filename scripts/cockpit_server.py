"""Lokaler Loopback-Server fuer das neutrale Clanker-Cockpit."""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urlparse

LLM_ERRORS = (
    urllib.error.URLError,
    TimeoutError,
    OSError,
    ValueError,
    KeyError,
    IndexError,
    json.JSONDecodeError,
)
MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20 MB Rohdatei

ROOT = Path(__file__).resolve().parents[1]
COCKPIT_FILE = ROOT / "design" / "cockpit-prototype" / "index.html"
LOOPBACK_HOST = "127.0.0.1"

SENSITIVE_PATTERNS = (
    r"\blosch(?:e|en)\b",
    r"\blösch(?:e|en)\b",
    r"\bdelete\b",
    r"\brm\s+",
    r"\bdeploy\b",
    r"\bmerge\b",
    r"\bpublic(?:\s+|-)?port\b",
)

# Anschluss an den lokalen LiteLLM-Router (OpenAI-kompatibel). Key NUR aus der Umgebung,
# nie im Code. Ist kein Key gesetzt, bleibt das Cockpit offline (lokale Stub-Antwort).
LLM_BASE = os.environ.get("CLANKER_LLM_BASE", "http://127.0.0.1:4000/v1")
LLM_KEY = os.environ.get("LITELLM_MASTER_KEY") or os.environ.get("CLANKER_LLM_KEY")
LLM_MODEL = os.environ.get("CLANKER_MODEL", "gemini-free")


def llm_enabled() -> bool:
    """True, wenn ein LiteLLM-Key in der Umgebung steht (sonst reiner Offline-Betrieb)."""
    return bool(LLM_KEY)


def ask_litellm(
    message: str,
    timeout: float = 30.0,
    model: str | None = None,
) -> str:
    """Leitet die Nachricht an den lokalen LiteLLM-Router weiter und gibt die Antwort zurück."""
    body = json.dumps(
        {
            "model": model or LLM_MODEL,
            "messages": [{"role": "user", "content": message}],
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        f"{LLM_BASE}/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {LLM_KEY}",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return str(payload["choices"][0]["message"]["content"]).strip()


def cockpit_status() -> dict[str, Any]:
    model_configured = llm_enabled()
    return {
        "status": "ok",
        "state": "idle",
        "provider": "litellm" if model_configured else None,
        "model": LLM_MODEL if model_configured else None,
        "model_configured": model_configured,
        "fallback": None,
        "fallback_status": "unknown",
        "network_status": "not_checked",
        "web_search_configured": web_enabled(),
        "upload_available": True,
        "upload_max_bytes": MAX_UPLOAD_BYTES,
    }


def cockpit_chat(message: str) -> dict[str, Any]:
    text = message.strip()
    if not text:
        return {
            "status": "invalid",
            "state": "idle",
            "reply": "Nachricht darf nicht leer sein.",
        }
    if any(re.search(pattern, text, re.IGNORECASE) for pattern in SENSITIVE_PATTERNS):
        return {
            "status": "needs_confirmation",
            "state": "alert",
            "reply": (
                "Diese Anfrage kann sicherheitskritisch sein. "
                "Es wurde nichts ausgeführt; ausdrückliche Freigabe ist erforderlich."
            ),
        }
    if llm_enabled():
        try:
            reply = ask_litellm(text)
        except LLM_ERRORS:
            return {
                "status": "error",
                "state": "alert",
                "reply": "Der KI-Dienst ist nicht erreichbar. Die Anfrage wurde nicht ausgeführt.",
            }
        return {"status": "ok", "state": "idle", "reply": reply, "source": "litellm"}
    return {
        "status": "unavailable",
        "state": "alert",
        "reply": "Kein KI-Modell ist konfiguriert. Die Anfrage wurde nicht ausgeführt.",
    }


def _studypilot():
    """Lädt die StudyPilot-Bausteine (Guard, Dokument, Karteikarten) aus dem Repo."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from skills.studypilot.scripts import document, flashcards, studypilot_guard
    return document, flashcards, studypilot_guard


def summarize_document(text: str) -> str:
    """Fasst Dokumenttext über den freien Motor zusammen und schlägt Karteikarten vor."""
    prompt = (
        "Fasse den folgenden Studientext auf Deutsch in 3–5 Sätzen zusammen. "
        "Erstelle danach genau 5 Karteikarten, strikt im Format 'Begriff: Erklärung', "
        "eine pro Zeile, ohne weitere Erklärungen.\n\nTEXT:\n" + text
    )
    if not llm_enabled():
        return "Offline: keine KI-Zusammenfassung (kein Modell verbunden)."
    try:
        return ask_litellm(prompt, timeout=60.0)
    except LLM_ERRORS:
        return "Zusammenfassung nicht möglich – Motor gerade nicht erreichbar."


# --- Internet-Suche über die offizielle Brave-Search-API (kostenlos, kein Scraping) ---
BRAVE_ENDPOINT = os.environ.get("BRAVE_ENDPOINT", "https://api.search.brave.com/res/v1/web/search")
BRAVE_KEY = os.environ.get("BRAVE_API_KEY")


def web_enabled() -> bool:
    """True, wenn ein Brave-API-Key in der Umgebung steht."""
    return bool(BRAVE_KEY)


def web_search(query: str, count: int = 5, timeout: float = 15.0) -> list[dict[str, str]]:
    """Fragt die offizielle Brave-Search-API ab und gibt die Treffer zurück (nur Lesen)."""
    url = BRAVE_ENDPOINT + "?" + urlencode({"q": query, "count": count})
    request = urllib.request.Request(
        url, headers={"Accept": "application/json", "X-Subscription-Token": BRAVE_KEY or ""}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    results = []
    for item in (payload.get("web", {}).get("results", []) or [])[:count]:
        results.append({
            "title": str(item.get("title", "")),
            "url": str(item.get("url", "")),
            "description": str(item.get("description", "")),
        })
    return results


def web_answer(query: str) -> dict[str, Any]:
    """Sucht im Web und lässt den freien Motor eine Antwort mit Quellen formulieren."""
    if not web_enabled():
        return {"status": "error", "state": "idle", "sources": [],
                "reply": "Web-Suche ist noch nicht eingerichtet (BRAVE_API_KEY fehlt in der .env)."}
    try:
        results = web_search(query)
    except LLM_ERRORS:
        return {"status": "error", "state": "idle", "sources": [],
                "reply": "Web-Suche gerade nicht erreichbar."}
    if not results:
        return {"status": "ok", "state": "idle", "reply": "Keine Treffer gefunden.", "sources": []}
    context = "\n".join(
        f"[{i + 1}] {r['title']}\n{r['url']}\n{r['description']}" for i, r in enumerate(results)
    )
    sources = [{"title": r["title"], "url": r["url"]} for r in results]
    if not llm_enabled():
        return {"status": "ok", "state": "idle", "reply": context, "sources": sources}
    prompt = (
        "Beantworte die Frage knapp auf Deutsch, ausschließlich anhand der Suchergebnisse, "
        "mit Quellenverweisen wie [1], [2]. Reichen die Ergebnisse nicht, sag das.\n\n"
        "FRAGE: " + query + "\n\nSUCHERGEBNISSE:\n" + context
    )
    try:
        reply = ask_litellm(prompt, timeout=60.0)
    except LLM_ERRORS:
        reply = context
    return {"status": "ok", "state": "idle", "reply": reply, "sources": sources}


CARDS_FILE = ROOT / "data" / "cards.json"


def load_cards() -> list[list[str]]:
    """Lädt die gesammelten Karteikarten (lokal, nur auf diesem Host)."""
    try:
        data = json.loads(CARDS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [[str(c[0]), str(c[1])] for c in data if isinstance(c, (list, tuple)) and len(c) == 2]


def add_cards(cards: Any) -> None:
    """Hängt neue Karteikarten an die lokale Sammlung an."""
    if not cards:
        return
    existing = load_cards()
    existing.extend([[str(c[0]), str(c[1])] for c in cards if len(c) == 2])
    try:
        CARDS_FILE.parent.mkdir(parents=True, exist_ok=True)
        CARDS_FILE.write_text(json.dumps(existing, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def cards_to_tsv(cards: list[list[str]]) -> str:
    """Anki-importierbares TSV: Vorderseite<TAB>Rückseite, eine Karte pro Zeile."""
    return "\n".join(c[0] + "\t" + c[1] for c in cards)


def process_document(
    filename: str,
    data: bytes,
    max_chars: int = 12000,
    full_analysis: bool = False,
    analysis_model: str = "gemini-free",
    analysis_llm: Callable[[str], str] | None = None,
) -> dict[str, Any]:
    """Prüft, extrahiert, fasst zusammen und analysiert optional lokal."""
    document, flashcards, guard = _studypilot()
    safe_name = Path(filename).name or "upload"

    patterns_file = ROOT / "skills" / "studypilot" / "config" / "protected_patterns.example.txt"
    local = ROOT / "skills" / "studypilot" / "config" / "protected_patterns.local.txt"
    patterns = guard.load_patterns(local if local.is_file() else patterns_file)
    if guard.is_protected(safe_name, patterns):
        return {"status": "blocked", "filename": safe_name,
                "message": "Datei durch StudyPilot-Schutzfilter blockiert."}

    suffix = Path(safe_name).suffix.casefold() or ".bin"
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            suffix=suffix,
            delete=False,
            dir=ROOT,
        ) as tmp:
            tmp_path = Path(tmp.name)
            tmp.write(data)
        extracted = document.extract_document(tmp_path)
        text = extracted.text
    finally:
        if tmp_path is not None:
            try:
                tmp_path.unlink()
            except OSError:
                pass

    if extracted.error or text.startswith(("backend <", "datei nicht", "pdf konnte")):
        return {"status": "error", "filename": safe_name, "message": text}
    text = text.strip()
    if not text:
        return {"status": "error", "filename": safe_name,
                "message": "Kein Text im Dokument gefunden (evtl. ein gescanntes PDF ohne Textebene)."}

    citation_status = "zitat_vorhanden" if guard.has_citation(text) else "unbestätigt"
    summary = summarize_document(text[:max_chars])
    cards = flashcards.text_to_cards(summary)
    add_cards(cards)
    result: dict[str, Any] = {
        "status": "ok",
        "filename": safe_name,
        "chars": len(text),
        "citation_status": citation_status,
        "summary": summary,
        "cards": cards,
        "cards_tsv": flashcards.cards_to_tsv(cards),
    }
    if full_analysis:
        from skills.studypilot.scripts import pipeline

        try:
            analysis_result = pipeline.analyze_extracted_document(
                extracted,
                llm_call=analysis_llm,
                model=analysis_model,
            )
        except pipeline.analysis.AnalysisError as exc:
            result["analysis_status"] = "error"
            result["analysis_error"] = str(exc)
        else:
            result["analysis_status"] = "ok"
            result["analysis"] = analysis_result
            result["analysis_markdown"] = pipeline.analysis.to_markdown(
                analysis_result
            )
    return result


class CockpitHandler(BaseHTTPRequestHandler):
    def send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/status":
            self.send_json(200, cockpit_status())
            return
        if path == "/api/cards":
            self.send_json(200, {"status": "ok", "cards": load_cards()})
            return
        if path == "/api/cards.tsv":
            body = cards_to_tsv(load_cards()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/tab-separated-values; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="clanker-karten.tsv"')
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return
        if path not in ("", "/"):
            self.send_json(404, {"status": "not_found"})
            return
        if not COCKPIT_FILE.is_file():
            self.send_json(404, {"status": "not_found", "message": "Cockpit-Datei fehlt."})
            return
        body = COCKPIT_FILE.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > MAX_UPLOAD_BYTES + 2_000_000:
                return None
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, json.JSONDecodeError):
            return None
        return payload if isinstance(payload, dict) else None

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/chat":
            payload = self._read_json()
            message = payload.get("message") if payload else None
            if not isinstance(message, str):
                self.send_json(400, {"status": "invalid", "reply": "message muss ein String sein."})
                return
            result = cockpit_chat(message)
            response_status = {
                "invalid": 400,
                "error": 503,
                "unavailable": 503,
            }.get(result["status"], 200)
            self.send_json(response_status, result)
            return
        if path == "/api/upload":
            payload = self._read_json()
            name = payload.get("filename") if payload else None
            b64 = payload.get("content_base64") if payload else None
            if not isinstance(name, str) or not isinstance(b64, str):
                self.send_json(400, {"status": "invalid", "message": "filename und content_base64 nötig."})
                return
            try:
                data = base64.b64decode(b64, validate=True)
            except (ValueError, TypeError):
                self.send_json(400, {"status": "invalid", "message": "content_base64 ist kein gültiges Base64."})
                return
            if len(data) > MAX_UPLOAD_BYTES:
                self.send_json(400, {"status": "error", "message": "Datei zu groß (max. 20 MB)."})
                return
            full_analysis = payload.get("full_analysis", False)
            if not isinstance(full_analysis, bool):
                self.send_json(
                    400,
                    {
                        "status": "invalid",
                        "message": "full_analysis muss ein Boolean sein.",
                    },
                )
                return
            result = process_document(
                name,
                data,
                full_analysis=full_analysis,
            )
            self.send_json(200 if result["status"] == "ok" else 400, result)
            return
        if path == "/api/web":
            payload = self._read_json()
            query = payload.get("query") if payload else None
            if not isinstance(query, str) or not query.strip():
                self.send_json(400, {"status": "invalid", "reply": "query nötig.", "sources": []})
                return
            self.send_json(200, web_answer(query.strip()))
            return
        self.send_json(404, {"status": "not_found"})

    def log_message(self, format: str, *args: object) -> None:
        return


def create_server(host: str = LOOPBACK_HOST, port: int = 18790) -> ThreadingHTTPServer:
    if host != LOOPBACK_HOST:
        raise ValueError("Cockpit darf nur an 127.0.0.1 gebunden werden.")
    if not 1 <= port <= 65535:
        raise ValueError("Port muss zwischen 1 und 65535 liegen.")
    return ThreadingHTTPServer((host, port), CockpitHandler)


def main() -> int:
    parser = argparse.ArgumentParser(description="Startet das lokale Clanker-Cockpit.")
    parser.add_argument("--port", type=int, default=18790)
    args = parser.parse_args()
    try:
        server = create_server(port=args.port)
    except ValueError as error:
        parser.error(str(error))
    print(f"Cockpit: http://127.0.0.1:{server.server_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
