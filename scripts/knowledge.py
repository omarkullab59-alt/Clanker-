"""Wissensquellen über offizielle, kostenlose APIs (kein Scraping).

Start: Wikipedia (MediaWiki-API). Liefert Treffer und eine Zusammenfassung des
besten Treffers – immer MIT Quell-Link. Deutsch bevorzugt, Englisch als Rückfall.
Der Netzzugriff ist injizierbar (``opener``), damit Tests ohne Netz laufen.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any
from urllib.parse import quote, urlencode

USER_AGENT = "Clanker/1.0 (open-source Lernassistent; https://github.com/omarkullab59-alt/Clanker-)"

Opener = Callable[[urllib.request.Request, float], Any]


class KnowledgeError(RuntimeError):
    """Eine Wissensquelle war nicht erreichbar oder lieferte ungültige Daten."""


def _default_opener(request: urllib.request.Request, timeout: float):
    return urllib.request.urlopen(request, timeout=timeout)


def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "").strip()


def _title_path(title: str) -> str:
    return quote(title.replace(" ", "_"), safe="")


def _get_json(url: str, *, timeout: float, opener: Opener | None) -> dict[str, Any]:
    opener = opener or _default_opener
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    try:
        with opener(request, timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise KnowledgeError(f"Wissensquelle nicht erreichbar: {type(error).__name__}") from error


def wikipedia_search(
    query: str,
    *,
    lang: str = "de",
    limit: int = 5,
    timeout: float = 15.0,
    opener: Opener | None = None,
) -> list[dict[str, str]]:
    params = urlencode(
        {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "format": "json",
            "srlimit": max(1, min(int(limit), 10)),
        }
    )
    data = _get_json(
        f"https://{lang}.wikipedia.org/w/api.php?{params}", timeout=timeout, opener=opener
    )
    hits = data.get("query", {}).get("search", []) or []
    results = []
    for hit in hits:
        title = hit.get("title", "")
        if not title:
            continue
        results.append(
            {
                "title": title,
                "snippet": _strip_html(hit.get("snippet", "")),
                "url": f"https://{lang}.wikipedia.org/wiki/{_title_path(title)}",
            }
        )
    return results


def wikipedia_summary(
    title: str,
    *,
    lang: str = "de",
    timeout: float = 15.0,
    opener: Opener | None = None,
) -> dict[str, str]:
    data = _get_json(
        f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{_title_path(title)}",
        timeout=timeout,
        opener=opener,
    )
    url = data.get("content_urls", {}).get("desktop", {}).get("page", "")
    return {
        "title": data.get("title", title),
        "summary": data.get("extract", ""),
        "url": url,
    }


def lookup(
    query: str,
    *,
    lang: str = "de",
    timeout: float = 15.0,
    opener: Opener | None = None,
) -> dict[str, Any]:
    """Sucht und holt die Zusammenfassung des besten Treffers, mit Quelle (DE, Fallback EN)."""
    clean = (query or "").strip()
    if not clean:
        return {"status": "invalid", "message": "Suchbegriff darf nicht leer sein.", "results": []}

    used_lang = lang
    results = wikipedia_search(clean, lang=lang, timeout=timeout, opener=opener)
    if not results and lang != "en":
        used_lang = "en"
        results = wikipedia_search(clean, lang="en", timeout=timeout, opener=opener)
    if not results:
        return {
            "status": "empty",
            "query": clean,
            "results": [],
            "message": "Keine Wikipedia-Treffer gefunden.",
        }

    top = results[0]
    try:
        summary = wikipedia_summary(top["title"], lang=used_lang, timeout=timeout, opener=opener)
    except KnowledgeError:
        summary = {"title": top["title"], "summary": top["snippet"], "url": top["url"]}

    return {
        "status": "ok",
        "source": "wikipedia",
        "query": clean,
        "title": summary.get("title") or top["title"],
        "summary": summary.get("summary") or top["snippet"],
        "url": summary.get("url") or top["url"],
        "results": results,
    }
