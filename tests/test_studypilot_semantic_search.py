import json
import sys

from skills.studypilot.scripts import library, semantic_search
from skills.studypilot.scripts.document import DocumentContent, DocumentPage
from skills.studypilot.scripts.pipeline import search_library_with_status


class MockEmbedder:
    provider = "local"
    model = "mock-vectors"

    def __init__(self):
        self.calls = []

    def embed_many(self, texts):
        self.calls.append(list(texts))
        vectors = []
        for text in texts:
            lowered = text.casefold()
            if lowered.strip() == "alpha":
                vector = [1.0, 0.0]
            elif "alpha appears" in lowered:
                vector = [0.0, 1.0]
            elif any(term in lowered for term in ("orbit", "spacecraft", "meaning")):
                vector = [1.0, 0.0]
            else:
                vector = [0.0, 1.0]
            vectors.append(vector)
        return vectors


def _save_document(database, document_id, pages, title):
    library.save_document(
        {"bibliographic_information": {"title": title}},
        DocumentContent(tuple(DocumentPage(number, text) for number, text in pages)),
        model="gemini-free",
        document_id=document_id,
        database_path=database,
    )


def test_configured_provider_is_selected_and_invalid_values_are_reported(monkeypatch):
    monkeypatch.setenv("EMBEDDINGS", "GeMiNi")
    assert semantic_search.configured_provider() == "gemini"

    monkeypatch.setenv("EMBEDDINGS", "remote")
    try:
        semantic_search.create_embedder()
    except semantic_search.EmbeddingUnavailableError as exc:
        assert "local" in str(exc)
        assert "gemini" in str(exc)
    else:
        raise AssertionError("Invalid embedding provider should be rejected.")


def test_semantic_search_persists_vectors_and_returns_page_references(tmp_path):
    database = tmp_path / "library.sqlite3"
    _save_document(
        database,
        "orbital-study",
        [(9, "Orbital mechanics describe spacecraft trajectories.")],
        "Orbital study",
    )
    _save_document(
        database,
        "unrelated-study",
        [(3, "A discussion about public administration.")],
        "Unrelated study",
    )
    embedder = MockEmbedder()

    first = semantic_search.search(
        "spacecraft",
        mode="semantic",
        database_path=database,
        embedder=embedder,
    )
    second = semantic_search.search(
        "spacecraft",
        mode="semantic",
        database_path=database,
        embedder=embedder,
    )

    assert first["status"] == "ok"
    assert first["results"][0]["document_id"] == "orbital-study"
    assert first["results"][0]["page_number"] == 9
    assert second["results"][0]["page_number"] == 9
    assert len(embedder.calls[0]) == 2
    assert embedder.calls[1] == ["spacecraft"]
    with library._connect(database) as connection:
        row = connection.execute(
            "SELECT count(*) AS count FROM document_embeddings"
        ).fetchone()
    assert row["count"] == 2

    _save_document(
        database,
        "orbital-study",
        [(11, "Updated public administration passage.")],
        "Updated study",
    )
    updated = semantic_search.search(
        "spacecraft",
        mode="semantic",
        database_path=database,
        embedder=embedder,
    )
    updated_hit = next(
        hit for hit in updated["results"] if hit["document_id"] == "orbital-study"
    )
    assert updated_hit["page_number"] == 11
    assert "Updated public administration" in updated_hit["snippet"]


def test_missing_local_provider_falls_back_to_fulltext(tmp_path, monkeypatch):
    database = tmp_path / "library.sqlite3"
    _save_document(
        database,
        "fallback-study",
        [(4, "A distinctive fulltext fallback phrase.")],
        "Fallback study",
    )

    monkeypatch.setitem(sys.modules, "sentence_transformers", None)
    monkeypatch.setenv("EMBEDDINGS", "local")

    result = semantic_search.search(
        "distinctive fallback",
        mode="semantic",
        database_path=database,
    )

    assert result["status"] == "fallback"
    assert result["mode"] == "fulltext"
    assert "sentence-transformers fehlt" in result["message"]
    assert result["results"][0]["document_id"] == "fallback-study"
    assert result["results"][0]["page_number"] == 4


def test_pipeline_exposes_search_modes_and_fallback_status(tmp_path, monkeypatch):
    database = tmp_path / "library.sqlite3"
    _save_document(
        database,
        "pipeline-study",
        [(6, "A distinctive pipeline search phrase.")],
        "Pipeline study",
    )

    def unavailable(_provider):
        raise semantic_search.EmbeddingUnavailableError("Provider offline")

    monkeypatch.setattr(semantic_search, "create_embedder", unavailable)

    result = search_library_with_status(
        "distinctive pipeline",
        mode="semantic",
        library_path=database,
    )

    assert result["status"] == "fallback"
    assert result["results"][0]["document_id"] == "pipeline-study"
    assert result["results"][0]["page_number"] == 6


def test_hybrid_search_combines_fulltext_and_semantic_page_hits(tmp_path):
    database = tmp_path / "library.sqlite3"
    _save_document(
        database,
        "fulltext-study",
        [(2, "alpha appears in this exact fulltext match.")],
        "Fulltext study",
    )
    _save_document(
        database,
        "semantic-study",
        [(8, "This passage explains the meaning of orbital systems.")],
        "Semantic study",
    )

    result = semantic_search.search(
        "alpha",
        mode="hybrid",
        database_path=database,
        embedder=MockEmbedder(),
    )

    assert result["status"] == "ok"
    hits = {item["document_id"]: item for item in result["results"]}
    assert hits["fulltext-study"]["page_number"] == 2
    assert hits["semantic-study"]["page_number"] == 8
    assert hits["semantic-study"]["semantic_similarity"] == 1.0
    assert all("hybrid_score" in item for item in result["results"])


def test_gemini_embedder_uses_existing_litellm_route_without_network(monkeypatch):
    monkeypatch.setenv("LITELLM_MASTER_KEY", "test-key")
    requests = []

    class MockResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return json.dumps(
                {
                    "data": [
                        {"index": 1, "embedding": [0.0, 1.0]},
                        {"index": 0, "embedding": [1.0, 0.0]},
                    ]
                }
            ).encode("utf-8")

    def fake_urlopen(request, timeout):
        requests.append((request, timeout))
        return MockResponse()

    monkeypatch.setattr(semantic_search.urllib.request, "urlopen", fake_urlopen)

    vectors = semantic_search.GeminiEmbedder().embed_many(["first", "second"])

    request, timeout = requests[0]
    assert request.full_url == "http://127.0.0.1:4000/v1/embeddings"
    assert request.get_header("Authorization") == "Bearer test-key"
    assert json.loads(request.data)["model"] == "gemini-embedding-free"
    assert vectors == [[1.0, 0.0], [0.0, 1.0]]
    assert timeout == 60.0
