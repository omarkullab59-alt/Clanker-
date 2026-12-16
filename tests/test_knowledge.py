import json
from urllib.parse import parse_qs, urlparse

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


class _BytesResp:
    def __init__(self, body):
        self._body = body.encode("utf-8") if isinstance(body, str) else body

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


def _arxiv_feed(title="Open Science", doi="10.1234/example"):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom"
          xmlns:arxiv="http://arxiv.org/schemas/atom">
      <entry>
        <id>https://arxiv.org/abs/2401.01234v1</id>
        <updated>2024-01-03T00:00:00Z</updated>
        <published>2024-01-02T00:00:00Z</published>
        <title>{title}</title>
        <summary>A deterministic paper abstract.</summary>
        <author><name>Ada Example</name></author>
        <arxiv:doi>{doi}</arxiv:doi>
      </entry>
    </feed>"""


def _openalex_payload(title="Open Science", doi="https://doi.org/10.1234/example"):
    return {
        "results": [
            {
                "id": "https://openalex.org/W123",
                "display_name": title,
                "publication_year": 2024,
                "doi": doi,
                "authorships": [
                    {"author": {"display_name": "Ada Example"}},
                    {"author": {"display_name": "Ben Example"}},
                ],
                "abstract_inverted_index": {
                    "A": [0],
                    "reproducible": [1],
                    "abstract.": [2],
                },
            }
        ]
    }


def _paper_opener(arxiv=None, openalex=None):
    requests = []

    def opener(request, timeout):
        requests.append(request)
        if "export.arxiv.org/api/query" in request.full_url:
            return _BytesResp(arxiv if arxiv is not None else _arxiv_feed())
        if "api.openalex.org/works" in request.full_url:
            body = openalex if openalex is not None else _openalex_payload()
            return _BytesResp(body if isinstance(body, str) else json.dumps(body))
        raise AssertionError("unerwartete URL: " + request.full_url)

    opener.requests = requests
    return opener


def test_arxiv_search_parses_atom_and_includes_source_and_doi():
    opener = _paper_opener()
    result = knowledge.arxiv_search("open science", opener=opener)

    assert result == [
        {
            "title": "Open Science",
            "authors": ["Ada Example"],
            "year": 2024,
            "doi": "10.1234/example",
            "url": "https://arxiv.org/abs/2401.01234v1",
            "summary": "A deterministic paper abstract.",
            "source": "arxiv",
            "sources": ["arxiv"],
        }
    ]
    params = parse_qs(urlparse(opener.requests[0].full_url).query)
    assert params["search_query"] == ["all:open science"]


def test_openalex_search_parses_json_abstract_and_polite_mailto():
    opener = _paper_opener()
    result = knowledge.openalex_search(
        "open science", opener=opener, mailto="clanker@example.org"
    )

    assert result[0]["title"] == "Open Science"
    assert result[0]["authors"] == ["Ada Example", "Ben Example"]
    assert result[0]["year"] == 2024
    assert result[0]["doi"] == "https://doi.org/10.1234/example"
    assert result[0]["url"] == "https://doi.org/10.1234/example"
    assert result[0]["abstract"] == "A reproducible abstract."
    params = parse_qs(urlparse(opener.requests[0].full_url).query)
    assert params["mailto"] == ["clanker@example.org"]


def test_papers_lookup_merges_duplicates_and_keeps_source_links():
    opener = _paper_opener()
    result = knowledge.papers_lookup("open science", opener=opener)

    assert result["status"] == "ok"
    assert len(result["results"]) == 1
    paper = result["results"][0]
    assert paper["sources"] == ["arxiv", "openalex"]
    assert paper["doi"] == "10.1234/example"
    assert paper["url"] == "https://arxiv.org/abs/2401.01234v1"
    assert paper["summary"] == "A deterministic paper abstract."
    assert paper["abstract"] == "A reproducible abstract."


def test_papers_lookup_deduplicates_by_title_when_doi_is_missing():
    opener = _paper_opener(
        arxiv=_arxiv_feed(doi=""),
        openalex=_openalex_payload(doi=None),
    )

    result = knowledge.papers_lookup("open science", opener=opener)

    assert len(result["results"]) == 1
    assert result["results"][0]["sources"] == ["arxiv", "openalex"]


def test_papers_lookup_returns_empty_for_empty_valid_source_responses():
    empty_arxiv = (
        '<feed xmlns="http://www.w3.org/2005/Atom"></feed>'
    )
    result = knowledge.papers_lookup(
        "no match",
        opener=_paper_opener(arxiv=empty_arxiv, openalex={"results": []}),
    )

    assert result["status"] == "empty"
    assert result["results"] == []


@pytest.mark.parametrize(
    ("source", "body", "message"),
    [
        ("arxiv", "<not-atom>", "ungültiges Atom-XML"),
        ("openalex", "{not-json", "ungültiges JSON"),
    ],
)
def test_paper_sources_reject_malformed_responses(source, body, message):
    opener = _paper_opener(
        arxiv=body if source == "arxiv" else _arxiv_feed(),
        openalex=body if source == "openalex" else _openalex_payload(),
    )
    search = knowledge.arxiv_search if source == "arxiv" else knowledge.openalex_search

    with pytest.raises(knowledge.KnowledgeError, match=message):
        search("query", opener=opener)


def test_papers_lookup_raises_when_a_source_is_unreachable():
    def boom(request, timeout):
        raise OSError("offline")

    with pytest.raises(knowledge.KnowledgeError):
        knowledge.papers_lookup("test", opener=boom)


def test_paper_search_rejects_empty_query():
    with pytest.raises(knowledge.KnowledgeError, match="nicht leer"):
        knowledge.arxiv_search(" ")
