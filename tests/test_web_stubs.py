import importlib.util
from pathlib import Path

import pytest


ROOT = Path(__file__).parents[1]
SCRIPT = ROOT / "skills/web/scripts/web_search.py"
SPEC = importlib.util.spec_from_file_location("web_search_stub", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


@pytest.mark.parametrize("query", ["", "   ", None])
def test_web_search_rejects_empty_query(query):
    with pytest.raises(ValueError, match="query"):
        MODULE.web_search(query)


def test_web_search_returns_structured_placeholder():
    result = MODULE.web_search("  Beispiele  ")

    assert result == {
        "status": "stub",
        "query": "Beispiele",
        "results": [],
        "backend": "none",
    }


@pytest.mark.parametrize(
    "url",
    ["", "example.org", "ftp://example.org", "http://", None],
)
def test_open_page_rejects_invalid_url(url):
    with pytest.raises(ValueError):
        MODULE.open_page(url)


def test_open_page_accepts_http_and_https_placeholders():
    http_result = MODULE.open_page("http://example.test/demo")
    https_result = MODULE.open_page("https://example.test/")

    assert http_result["status"] == "stub"
    assert http_result["url"] == "http://example.test/demo"
    assert https_result["url"] == "https://example.test/"
    assert http_result["backend"] == "none"
    assert http_result["content"] == ""
