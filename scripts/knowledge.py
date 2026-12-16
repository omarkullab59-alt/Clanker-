"""Wissensquellen über offizielle, kostenlose APIs (kein Scraping).

Wikipedia, arXiv und OpenAlex. Alle Treffer enthalten einen Quell-Link; Treffer
aus der Papersuche enthalten zusätzlich eine DOI, falls die Quelle eine liefert.
Der Netzzugriff ist injizierbar (``opener``), damit Tests ohne Netz laufen.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable
from typing import Any
from urllib.parse import quote, urlencode

USER_AGENT = "Clanker/1.0 (open-source Lernassistent; https://github.com/omarkullab59-alt/Clanker-)"
ARXIV_ENDPOINT = "http://export.arxiv.org/api/query"
OPENALEX_ENDPOINT = "https://api.openalex.org/works"
OPENALEX_MAILTO = "clanker@example.org"
ATOM_NAMESPACE = "{http://www.w3.org/2005/Atom}"
ARXIV_NAMESPACE = "{http://arxiv.org/schemas/atom}"

Opener = Callable[[urllib.request.Request, float], Any]


class KnowledgeError(RuntimeError):
    """Eine Wissensquelle war nicht erreichbar oder lieferte ungültige Daten."""


def _default_opener(request: urllib.request.Request, timeout: float):
    return urllib.request.urlopen(request, timeout=timeout)


def _read_response(
    request: urllib.request.Request,
    *,
    timeout: float,
    opener: Opener | None,
) -> bytes:
    open_request = opener or _default_opener
    try:
        with open_request(request, timeout) as response:
            return response.read()
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise KnowledgeError(
            f"Wissensquelle nicht erreichbar: {type(error).__name__}"
        ) from error


def _paper_query(query: str, limit: int) -> tuple[str, int]:
    clean = query.strip() if isinstance(query, str) else ""
    if not clean:
        raise KnowledgeError("Suchbegriff darf nicht leer sein.")
    if len(clean) > 1000:
        raise KnowledgeError("Suchbegriff darf höchstens 1000 Zeichen enthalten.")
    return clean, max(1, min(int(limit), 20))


def _text(element: ET.Element | None) -> str:
    return " ".join("".join(element.itertext()).split()) if element is not None else ""


def _normalize_doi(doi: str) -> str:
    clean = doi.strip()
    clean = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", clean, flags=re.IGNORECASE)
    return clean.casefold()


def _normalize_title(title: str) -> str:
    return " ".join(re.sub(r"[^\w]+", " ", title.casefold()).split())


def _openalex_abstract(inverted_index: Any) -> str:
    if not isinstance(inverted_index, dict):
        return ""
    words = []
    for word, positions in inverted_index.items():
        if not isinstance(word, str) or not isinstance(positions, list):
            continue
        words.extend(
            (position, word)
            for position in positions
            if isinstance(position, int) and position >= 0
        )
    return " ".join(word for _, word in sorted(words))


def arxiv_search(
    query: str,
    opener: Opener | None = None,
    max_results: int = 3,
    *,
    timeout: float = 15.0,
) -> list[dict[str, Any]]:
    """Sucht die offizielle arXiv-Atom-API und liefert Treffer samt Quell-Link."""
    clean, result_limit = _paper_query(query, max_results)
    url = ARXIV_ENDPOINT + "?" + urlencode(
        {
            "search_query": f"all:{clean}",
            "start": 0,
            "max_results": result_limit,
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
    )
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/atom+xml"},
    )
    body = _read_response(request, timeout=timeout, opener=opener)
    try:
        root = ET.fromstring(body)
    except ET.ParseError as error:
        raise KnowledgeError("arXiv lieferte ungültiges Atom-XML.") from error
    if root.tag != f"{ATOM_NAMESPACE}feed":
        raise KnowledgeError("arXiv lieferte kein gültiges Atom-Feed.")

    results = []
    for entry in root.findall(f"{ATOM_NAMESPACE}entry"):
        title = _text(entry.find(f"{ATOM_NAMESPACE}title"))
        identifier = _text(entry.find(f"{ATOM_NAMESPACE}id"))
        if not title or not identifier:
            continue
        alternate_link = next(
            (
                link.get("href", "")
                for link in entry.findall(f"{ATOM_NAMESPACE}link")
                if link.get("rel") == "alternate" and link.get("href")
            ),
            identifier,
        )
        published = _text(entry.find(f"{ATOM_NAMESPACE}published"))
        authors = [
            _text(author.find(f"{ATOM_NAMESPACE}name"))
            for author in entry.findall(f"{ATOM_NAMESPACE}author")[:3]
        ]
        authors = [author for author in authors if author]
        doi = _text(entry.find(f"{ARXIV_NAMESPACE}doi"))
        summary = _text(entry.find(f"{ATOM_NAMESPACE}summary"))
        results.append(
            {
                "title": title,
                "authors": authors,
                "published": published,
                "doi": doi or None,
                "url": alternate_link,
                "summary": summary[:500] + ("…" if len(summary) > 500 else ""),
                "source": "arxiv",
                "sources": ["arxiv"],
            }
        )
    return results[:result_limit]


def openalex_search(
    query: str,
    opener: Opener | None = None,
    max_results: int = 3,
    *,
    timeout: float = 15.0,
    mailto: str = OPENALEX_MAILTO,
) -> list[dict[str, Any]]:
    """Sucht OpenAlex Works (kostenlos, ohne Key) mit polite-pool-mailto-Parameter."""
    clean, result_limit = _paper_query(query, max_results)
    url = OPENALEX_ENDPOINT + "?" + urlencode(
        {"search": clean, "per-page": result_limit, "mailto": mailto}
    )
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    body = _read_response(request, timeout=timeout, opener=opener)
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise KnowledgeError("OpenAlex lieferte ungültiges JSON.") from error
    if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
        raise KnowledgeError("OpenAlex lieferte keine gültige Trefferliste.")

    results = []
    for work in payload["results"]:
        if not isinstance(work, dict):
            continue
        title = work.get("display_name") or work.get("title")
        if not isinstance(title, str) or not title.strip():
            continue
        authorships = work.get("authorships") or []
        if not isinstance(authorships, list):
            authorships = []
        authors = [
            authorship.get("author", {}).get("display_name", "")
            for authorship in authorships[:3]
            if isinstance(authorship, dict)
            and isinstance(authorship.get("author"), dict)
            and authorship["author"].get("display_name")
        ]
        doi = work.get("doi")
        primary_location = work.get("primary_location")
        landing_url = (
            primary_location.get("landing_page_url")
            if isinstance(primary_location, dict)
            else None
        )
        openalex_url = work.get("id")
        url = doi or openalex_url or landing_url
        if not isinstance(url, str) or not url.strip():
            continue
        year = work.get("publication_year")
        primary_source = (
            primary_location.get("source")
            if isinstance(primary_location, dict)
            else None
        )
        venue = (
            primary_source.get("display_name")
            if isinstance(primary_source, dict)
            else None
        )
        results.append(
            {
                "title": title.strip(),
                "authors": authors,
                "year": year if isinstance(year, int) else None,
                "doi": doi if isinstance(doi, str) and doi.strip() else None,
                "url": url,
                "venue": venue or "",
                "abstract": _openalex_abstract(work.get("abstract_inverted_index")),
                "source": "openalex",
                "sources": ["openalex"],
            }
        )
    return results[:result_limit]


def papers_lookup(
    query: str,
    *,
    max_results: int = 3,
    timeout: float = 15.0,
    opener: Opener | None = None,
    mailto: str = OPENALEX_MAILTO,
) -> dict[str, Any]:
    """Sucht arXiv und OpenAlex, vereinigt Treffer und dedupliziert Titel/DOI."""
    clean, result_limit = _paper_query(query, max_results)
    arxiv_results = arxiv_search(
        clean, opener=opener, max_results=result_limit, timeout=timeout
    )
    openalex_results = openalex_search(
        clean,
        opener=opener,
        max_results=result_limit,
        timeout=timeout,
        mailto=mailto,
    )
    results: list[dict[str, Any]] = []
    by_doi: dict[str, dict[str, Any]] = {}
    by_title: dict[str, dict[str, Any]] = {}
    for paper in arxiv_results + openalex_results:
        title_key = _normalize_title(paper["title"])
        doi_key = _normalize_doi(paper["doi"]) if paper.get("doi") else ""
        existing = by_doi.get(doi_key) if doi_key else None
        if existing is None and title_key:
            title_match = by_title.get(title_key)
            if title_match is not None and (
                not doi_key
                or not title_match.get("doi")
                or _normalize_doi(title_match["doi"]) == doi_key
            ):
                existing = title_match
        if existing is None:
            results.append(paper)
            if doi_key:
                by_doi[doi_key] = paper
            if title_key:
                by_title[title_key] = paper
            continue

        for field in ("doi", "abstract", "summary", "year"):
            if not existing.get(field) and paper.get(field):
                existing[field] = paper[field]
        existing["sources"] = sorted(set(existing["sources"] + paper["sources"]))
        if doi_key:
            by_doi[doi_key] = existing
        if title_key:
            by_title[title_key] = existing

    for paper in results:
        paper.setdefault("doi", None)
    return {
        "status": "ok" if results else "empty",
        "source": "papers",
        "query": clean,
        "results": results,
        "message": "" if results else "Keine arXiv- oder OpenAlex-Treffer gefunden.",
    }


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
