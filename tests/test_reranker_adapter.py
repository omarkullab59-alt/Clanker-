import pytest

from scripts import reranker_adapter as ra


def test_rerank_sorts_desc():
    out = ra.rerank("q", ["a", "b", "c"], scorer=lambda q, cs: [0.2, 0.9, 0.5])
    assert [c for c, _ in out] == ["b", "c", "a"]


def test_rerank_empty_candidates():
    assert ra.rerank("q", [], scorer=lambda q, cs: []) == []


def test_rerank_empty_query_raises():
    with pytest.raises(ValueError):
        ra.rerank("  ", ["a"], scorer=lambda q, cs: [1.0])


def test_rerank_default_model_from_catalog():
    assert ra.default_model() == "cross-encoder/ms-marco-MiniLM-L-6-v2"


def test_rerank_unavailable_without_lib(monkeypatch):
    monkeypatch.setattr(ra, "available", lambda: False)
    with pytest.raises(ra.RerankerUnavailable):
        ra.rerank("q", ["a"])  # kein scorer -> echter Pfad
