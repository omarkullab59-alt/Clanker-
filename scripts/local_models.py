"""Optionale Anbindung kleiner LOKALER Modelle (Maschinenraum-Boden).

Lokale Modelle sind bei Clanker **nie der Hauptmotor** (CLAUDE.md Regel 4),
sondern der verlaessliche, kostenlose Boden: Rate-Limit-Fallback und
Hintergrund-Arbeiter, waehrend die freien gehosteten Modelle die Decke bilden.
Nur an ``127.0.0.1`` (Regel 7).

Standard ist Ollama (OpenAI-kompatibel) unter ``http://127.0.0.1:11434``. Der
Netzzugriff ist ueber einen injizierbaren ``opener`` testbar; in Tests gibt es
keine echten Netz-Aufrufe. Dieses Modul pingt nie beim Import – Erreichbarkeit
wird nur auf ausdruecklichen Aufruf geprueft.
"""

from __future__ import annotations

import json
import os
import urllib.request
from urllib.parse import urlparse

USER_AGENT = "Clanker/1.0 (lokaler Maschinenraum)"
DEFAULT_BASE = "http://127.0.0.1:11434"
_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}

# Praeferenz-Reihenfolge fuer kleine Arbeiter-Modelle (Teilstring-Treffer).
_SMALL_PREFERENCE = ("qwen", "llama3.2", "phi", "gemma", "mistral", "llama")


class LocalModelError(RuntimeError):
    """Fehler rund um das lokale Modell (z. B. Nicht-Loopback-Adresse)."""


def base_url() -> str:
    """Konfigurierte lokale Basis-URL (Env ``OLLAMA_BASE_URL``), sonst Standard."""
    return (os.environ.get("OLLAMA_BASE_URL") or DEFAULT_BASE).rstrip("/")


def _is_loopback(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return host in _LOOPBACK_HOSTS


def ensure_loopback(url: str) -> str:
    """Erzwingt 127.0.0.1/localhost (Regel 7); sonst ``LocalModelError``."""
    if not _is_loopback(url):
        raise LocalModelError(f"Lokales Modell nur an 127.0.0.1 erlaubt, nicht: {url}")
    return url


def local_configured() -> bool:
    """True, wenn ausdruecklich ein lokaler Endpunkt gesetzt ist (Env)."""
    return bool(os.environ.get("OLLAMA_BASE_URL"))


def _default_opener(request: urllib.request.Request, timeout: float):
    return urllib.request.urlopen(request, timeout=timeout)


def list_local_models(opener=None, timeout: float = 5.0) -> list[str]:
    """Installierte lokale Modelle (Ollama ``/api/tags``). Leere Liste wenn nicht erreichbar."""
    url = ensure_loopback(base_url()) + "/api/tags"
    open_request = opener or _default_opener
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with open_request(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError):
        return []
    models = payload.get("models") if isinstance(payload, dict) else None
    if not isinstance(models, list):
        return []
    names = []
    for item in models:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            names.append(item["name"])
    return names


def local_available(opener=None, timeout: float = 5.0) -> bool:
    """True, wenn mindestens ein lokales Modell erreichbar/installiert ist."""
    return bool(list_local_models(opener=opener, timeout=timeout))


def pick_small_model(models: list[str] | None = None, opener=None) -> str | None:
    """Waehlt ein kleines Arbeiter-Modell aus den installierten (Praeferenzliste)."""
    available = models if models is not None else list_local_models(opener=opener)
    if not available:
        return None
    low = [(m, m.lower()) for m in available]
    for pref in _SMALL_PREFERENCE:
        for original, lowered in low:
            if pref in lowered:
                return original
    return available[0]


def summary() -> dict:
    """Status ohne Netzzugriff – fuer die Cockpit-Anzeige.

    Pingt NICHT; meldet nur, ob ein Endpunkt konfiguriert ist und welcher.
    """
    url = base_url()
    return {
        "configured": local_configured(),
        "base": url,
        "loopback": _is_loopback(url),
        "role": "fallback",  # nie Hauptmotor
    }
