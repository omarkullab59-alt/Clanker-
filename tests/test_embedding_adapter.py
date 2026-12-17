import pytest

from scripts import embedding_adapter as ea


def test_default_model_from_catalog():
    assert ea.default_model() == "sentence-transformers/all-MiniLM-L6-v2"


def test_embed_with_stub_encoder():
    enc = lambda texts: [[float(len(t)), 1.0] for t in texts]
    out = ea.embed(["ab", "abcd"], encoder=enc)
    assert out == [[2.0, 1.0], [4.0, 1.0]]


def test_embed_empty_list():
    assert ea.embed([], encoder=lambda t: []) == []


def test_embed_rejects_non_list():
    with pytest.raises(TypeError):
        ea.embed("kein list", encoder=lambda t: [])


def test_embed_unavailable_raises_without_lib(monkeypatch):
    monkeypatch.setattr(ea, "available", lambda: False)
    with pytest.raises(ea.EmbeddingUnavailable):
        ea.embed(["x"])  # kein encoder injiziert -> echter Pfad -> unavailable


def test_available_is_bool():
    assert isinstance(ea.available(), bool)
