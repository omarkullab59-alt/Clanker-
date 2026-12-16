from skills.studypilot.scripts import library
from skills.studypilot.scripts.document import DocumentContent, DocumentPage


def test_document_roundtrip_preserves_analysis_metadata_chunks_and_history(tmp_path):
    database = tmp_path / "library.sqlite3"
    analysis = {
        "bibliographic_information": {
            "title": "Beispielstudie",
            "authors": "Ada Beispiel",
            "year": "2025",
        },
        "executive_summary": "Ein neutraler Beispielbefund.",
        "keywords": ["Verwaltung"],
        "topics": ["Öffentliche Dienste"],
    }
    source = DocumentContent((DocumentPage(3, "Ein neutraler Beispielbefund."),))

    document_id = library.save_document(
        analysis,
        source,
        model="gemini-free",
        document_id="study-1",
        database_path=database,
    )
    saved = library.get_document(document_id, database_path=database)

    assert saved is not None
    assert saved["analysis"] == analysis
    assert saved["title"] == "Beispielstudie"
    assert saved["authors"] == "Ada Beispiel"
    assert saved["year"] == "2025"
    assert saved["publication"] == "Nicht angegeben"
    assert saved["keywords"] == ["Verwaltung"]
    assert saved["topics"] == ["Öffentliche Dienste"]
    assert saved["chunks"] == [
        {
            "chunk_index": 0,
            "page_number": 3,
            "text": "Ein neutraler Beispielbefund.",
        }
    ]
    assert saved["analysis_history"][0]["model"] == "gemini-free"
    assert saved["analysis_history"][0]["analysis"] == analysis


def test_full_text_search_returns_document_id_and_source_page(tmp_path):
    database = tmp_path / "library.sqlite3"
    library.save_document(
        {
            "bibliographic_information": {
                "title": "Verwaltung im Wandel",
                "authors": "Ada Beispiel",
            },
            "executive_summary": "Reform neutral.",
        },
        DocumentContent(
            (
                DocumentPage(2, "Allgemeine Einleitung."),
                DocumentPage(7, "Verwaltungsreform verbessert öffentliche Dienste."),
            )
        ),
        model="groq-free",
        document_id="study-page",
        topics=["Verwaltungsreform"],
        database_path=database,
    )

    content_hits = library.search_documents("öffentliche Dienste", database_path=database)
    author_hits = library.search_documents("Ada Beispiel", database_path=database)
    topic_hits = library.search_documents(
        "Verwaltungsreform",
        database_path=database,
    )

    assert content_hits[0]["document_id"] == "study-page"
    assert content_hits[0]["page_number"] == 7
    assert "öffentliche" in content_hits[0]["snippet"].casefold()
    assert author_hits[0]["document_id"] == "study-page"
    assert author_hits[0]["page_number"] in {2, 7}
    assert topic_hits[0]["document_id"] == "study-page"
    assert topic_hits[0]["page_number"] in {2, 7}


def test_saving_same_document_id_updates_entry_and_appends_history(tmp_path):
    database = tmp_path / "library.sqlite3"
    first = DocumentContent((DocumentPage(1, "Alter Suchbegriff."),))
    second = DocumentContent((DocumentPage(4, "Aktualisierter Suchbegriff."),))

    library.save_document(
        {"bibliographic_information": {"title": "Erste Fassung"}},
        first,
        model="gemini-free",
        document_id="same-id",
        database_path=database,
    )
    library.save_document(
        {"bibliographic_information": {"title": "Aktualisierte Fassung"}},
        second,
        model="groq-free",
        document_id="same-id",
        database_path=database,
    )

    saved = library.get_document("same-id", database_path=database)
    assert saved is not None
    assert saved["title"] == "Aktualisierte Fassung"
    assert len(library.list_documents(database_path=database)) == 1
    assert [entry["model"] for entry in saved["analysis_history"]] == [
        "gemini-free",
        "groq-free",
    ]
    assert library.search_documents("Alter Suchbegriff", database_path=database) == []
    updated_hit = library.search_documents(
        "Aktualisierter Suchbegriff",
        database_path=database,
    )
    assert updated_hit[0]["page_number"] == 4


def test_read_operations_do_not_create_or_modify_a_library_database(tmp_path):
    database = tmp_path / "missing.sqlite3"

    assert library.list_documents(database_path=database) == []
    assert library.search_documents("query", database_path=database) == []
    assert library.get_document("missing", database_path=database) is None
    assert not database.exists()
