"""Offline-Stubs fuer Web-Suche und Seitenaufruf."""

from urllib.parse import urlparse


def web_search(query: str) -> dict:
    """Validiert eine Suchanfrage und gibt ein strukturiertes Platzhalter-Ergebnis."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query darf nicht leer sein")

    # TODO: Spaeter Browser Use als echtes Backend anbinden.
    # Dieser Stub darf kein Netz verwenden und liefert absichtlich keine Inhalte.
    return {
        "status": "stub",
        "query": query.strip(),
        "results": [],
        "backend": "none",
    }


def open_page(url: str) -> dict:
    """Validiert eine HTTP(S)-URL und gibt einen Platzhalter zurueck."""
    if not isinstance(url, str) or not url.strip():
        raise ValueError("url darf nicht leer sein")

    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("url muss mit http:// oder https:// beginnen")

    # TODO: Spaeter Browser Use als Backend mit explizitem Navigations-Gate anbinden.
    return {
        "status": "stub",
        "url": url.strip(),
        "title": "",
        "content": "",
        "backend": "none",
    }
