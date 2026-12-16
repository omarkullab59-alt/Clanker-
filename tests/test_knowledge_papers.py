import json
from urllib.parse import parse_qs, urlparse

import pytest

from scripts import knowledge


class _Response:
    def __init__(self, body):
        self.body = body.encode("utf-8") if isinstance(body, str) else body

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.body


def _atom_feed():
    authors = "".join(
        f"<author><name>Author {number}</name></author>" for number in range(1, 5)
    )
    long_summary = " ".join(["Example abstract"] * 60)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom"
          xmlns:arxiv="http://arxiv.org/schemas/atom">
      <entry>
        <id>https://arxiv.org/abs/2401.01234v1</id>
        <published>2024-01-02T00:00:00Z</published>
        <title>Open Science</title>
        <summary>{long_summary}</summary>
        {authors}
        <arxiv:doi>10.1234/example</arxiv:doi>
      </entry>
    </feed>"""


def _openalex_response():
    return {
        "results": [
            {
                "id": "https://openalex.org/W123",
                "display_name": "Open Science",
                "publication_year": 2024,
                "doi": "https://doi.org/10.1234/example",
                "authorships": [
                    {"author": {"display_name": f"Author {number}"}}
                    for number in range(1, 5)
                ],
                "primary_location": {
                    "landing_page_url": "https://doi.org/10.1234/example",
                    "source": {"display_name": "Example Journal"},
                },
                "abstract_inverted_index": {
                    "A": [0],
                    "reproducible": [1],
                    "abstract.": [2],
                },
            }
        ]
    }


def _stub_opener(arxiv=None, openalex=None):
    requests = []

    def opener(request, timeout=15):
        requests.append(request)
        if "export.arxiv.org/api/query" in request.full_url:
            body = _atom_feed() if arxiv is None else arxiv
        elif "api.openalex.org/works" in request.full_url:
            payload = _openalex_response() if openalex is None else openalex
            body = payload if isinstance(payload, str) else json.dumps(payload)
        else:
            raise AssertionError(f"Unexpected URL: {request.full_url}")
        return _Response(body)

    opener.requests = requests
    return opener


def test_arxiv_search_parses_atom_limits_fields_and_summary():
    opener = _stub_opener()

    results = knowledge.arxiv_search("open science", opener, max_results=3)

    assert len(results) == 1
    paper = results[0]
    assert paper["title"] == "Open Science"
    assert paper["authors"] == ["Author 1", "Author 2", "Author 3"]
    assert paper["published"] == "2024-01-02T00:00:00Z"
    assert paper["url"] == "https://arxiv.org/abs/2401.01234v1"
    assert len(paper["summary"]) == 501
    assert paper["summary"].endswith("…")
    assert paper["source"] == "arxiv"
    params = parse_qs(urlparse(opener.requests[0].full_url).query)
    assert params["max_results"] == ["3"]
    assert opener.requests[0].get_header("User-agent")


def test_openalex_search_parses_json_authors_year_venue_and_link():
    opener = _stub_opener()

    results = knowledge.openalex_search("open science", opener, max_results=3)

    assert len(results) == 1
    paper = results[0]
    assert paper["title"] == "Open Science"
    assert paper["authors"] == ["Author 1", "Author 2", "Author 3"]
    assert paper["year"] == 2024
    assert paper["url"] == "https://doi.org/10.1234/example"
    assert paper["venue"] == "Example Journal"
    assert paper["source"] == "openalex"
    params = parse_qs(urlparse(opener.requests[0].full_url).query)
    assert params["search"] == ["open science"]
    assert params["per-page"] == ["3"]


def test_papers_lookup_merges_duplicates_and_labels_aggregate_source():
    result = knowledge.papers_lookup("open science", opener=_stub_opener())

    assert result["status"] == "ok"
    assert result["source"] == "papers"
    assert result["query"] == "open science"
    assert len(result["results"]) == 1
    assert result["results"][0]["source"] == "arxiv"
    assert result["results"][0]["sources"] == ["arxiv", "openalex"]
    assert result["results"][0]["url"] == "https://arxiv.org/abs/2401.01234v1"


def test_papers_lookup_returns_empty_for_valid_empty_source_responses():
    result = knowledge.papers_lookup(
        "no results",
        opener=_stub_opener(
            arxiv='<feed xmlns="http://www.w3.org/2005/Atom"></feed>',
            openalex={"results": []},
        ),
    )

    assert result["status"] == "empty"
    assert result["source"] == "papers"
    assert result["results"] == []


@pytest.mark.parametrize(
    ("source", "payload"),
    [
        ("arxiv", "<not-atom>"),
        ("openalex", "{not-json"),
    ],
)
def test_paper_sources_raise_knowledge_error_for_malformed_responses(source, payload):
    opener = _stub_opener(
        arxiv=payload if source == "arxiv" else _atom_feed(),
        openalex=payload if source == "openalex" else _openalex_response(),
    )
    search = knowledge.arxiv_search if source == "arxiv" else knowledge.openalex_search

    with pytest.raises(knowledge.KnowledgeError):
        search("query", opener)


def test_papers_lookup_raises_knowledge_error_when_source_is_unreachable():
    def unavailable(_request, _timeout):
        raise OSError("offline")

    with pytest.raises(knowledge.KnowledgeError):
        knowledge.papers_lookup("query", opener=unavailable)
