import pytest

from scripts import classify_adapter as ca


def _embedder(texts):
    # text + labels -> einfache 2D-Vektoren
    def vec(t):
        return [1.0, 0.0] if "verwaltung" in t.lower() else [0.0, 1.0]
    return [vec(t) for t in texts]


def test_classify_scores():
    scores = ca.classify("Ein Verwaltungsthema", ["Verwaltung", "Musik"], embedder=_embedder)
    assert scores["Verwaltung"] > scores["Musik"]


def test_best_label():
    assert ca.best_label("Verwaltungsthema", ["Verwaltung", "Musik"], embedder=_embedder) == "Verwaltung"


def test_classify_empty_text_raises():
    with pytest.raises(ValueError):
        ca.classify("", ["a"], embedder=_embedder)


def test_classify_empty_labels_raises():
    with pytest.raises(ValueError):
        ca.classify("x", [], embedder=_embedder)


def test_classify_bad_embedder_count():
    with pytest.raises(ValueError):
        ca.classify("x", ["a", "b"], embedder=lambda ts: [[1.0, 0.0]])  # zu wenige Vektoren


def test_cosine_zero_vector():
    assert ca._cosine([0.0, 0.0], [1.0, 1.0]) == 0.0
