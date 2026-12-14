"""Lokaler Loopback-Server fuer das neutrale Clanker-Cockpit."""

from __future__ import annotations

import argparse
import json
import os
import re
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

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


def ask_litellm(message: str, timeout: float = 30.0) -> str:
    """Leitet die Nachricht an den lokalen LiteLLM-Router weiter und gibt die Antwort zurück."""
    body = json.dumps(
        {"model": LLM_MODEL, "messages": [{"role": "user", "content": message}]}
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
    return {
        "status": "ok",
        "state": "idle",
        "motor": "openclaw",
        "gateway": "127.0.0.1:18789",
        "provider": "litellm",
        "model": LLM_MODEL,
        "fallback": "groq-free",
        "tasks": {"running": 0, "queued": 0, "done": 0},
        "network": llm_enabled(),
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
        except (
            urllib.error.URLError,
            TimeoutError,
            OSError,
            ValueError,
            KeyError,
            IndexError,
            json.JSONDecodeError,
        ):
            return {
                "status": "ok",
                "state": "idle",
                "reply": "Motor gerade nicht erreichbar – Anfrage vorbereitet, aber nicht ausgeführt.",
                "source": "fallback",
            }
        return {"status": "ok", "state": "idle", "reply": reply, "source": "litellm"}
    return {
        "status": "ok",
        "state": "idle",
        "reply": "Lokale Cockpit-Antwort: Anfrage wurde vorbereitet, aber nicht ausgeführt.",
        "source": "stub",
    }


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

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path != "/api/chat":
            self.send_json(404, {"status": "not_found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, json.JSONDecodeError):
            self.send_json(400, {"status": "invalid", "reply": "Ungültiges JSON."})
            return
        message = payload.get("message") if isinstance(payload, dict) else None
        if not isinstance(message, str):
            self.send_json(400, {"status": "invalid", "reply": "message muss ein String sein."})
            return
        result = cockpit_chat(message)
        self.send_json(200 if result["status"] != "invalid" else 400, result)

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
