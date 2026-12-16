import json

import pytest

from scripts import knowledge


class _Resp:
    def __init__(self, obj):
        self._body = json.dumps(obj).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return self._body


def _opener(mapping):
    def opener(request, timeout):
        url = request.full_url
        for key, obj in mapping.items():
            if key in url:
                return _Resp(obj)
        raise AssertionError("unerwartete URL: " + url)

    return opener


def test_wikipedia_search_parses_and_strips_html():
    search = {"query": {"search": [{"title": "Public Management", "snippet": "<span>Verwaltung</span>"}]}}
    res = knowledge.wikipedia_search("public management", opener=_opener({"list=search": search}))
    assert res[0]["title"] == "Public Management"
    assert res[0]["snippet"] == "Verwaltung"
    assert "de.wikipedia.org/wiki/Public_Management" in res[0]["url"]


def test_wikipedia_summary_parses_extract_and_url():
    summ = {
        "title": "Public Management",
        "extract": "Zusammenfassung.",
        "content_urls": {"desktop": {"page": "https://de.wikipedia.org/wiki/Public_Management"}},
    }
    result = knowledge.wikipedia_summary("Public Management", opener=_opener({"/summary/": summ}))
    assert result["summary"] == "Zusammenfassung."
    assert result["url"].endswith("Public_Management")


def test_lookup_returns_summary_with_source():
    search = {"query": {"search": [{"title": "Public Management", "snippet": "<b>x</b>"}]}}
    summ = {
        "title": "Public Management",
        "extract": "Kurz erklärt.",
        "content_urls": {"desktop": {"page": "https://de.wikipedia.org/wiki/Public_Management"}},
    }
    result = knowledge.lookup(
        "public management", opener=_opener({"list=search": search, "/summary/": summ})
    )
    assert result["status"] == "ok"
    assert result["summary"] == "Kurz erklärt."
    assert result["url"].endswith("Public_Management")
    assert result["source"] == "wikipedia"


def test_lookup_rejects_empty_query():
    assert knowledge.lookup("   ")["status"] == "invalid"


def test_lookup_empty_results_after_fallback():
    empty = {"query": {"search": []}}
    result = knowledge.lookup("qwxzlkjhasd", opener=_opener({"list=search": empty}))
    assert result["status"] == "empty"


def test_unreachable_source_raises_knowledge_error():
    def boom(request, timeout):
        raise OSError("kein Netz")

    with pytest.raises(knowledge.KnowledgeError):
        knowledge.wikipedia_search("x", opener=boom)
