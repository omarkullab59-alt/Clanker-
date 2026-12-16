import base64
import json
import socket
import sys
import threading
import urllib.error
import urllib.request

import pytest

from scripts import cockpit_server
from scripts.cockpit_server import create_server
from skills.studypilot.scripts import analysis, library
from skills.studypilot.scripts.document import DocumentContent, DocumentPage


@pytest.fixture
def phase6_server(tmp_path, monkeypatch):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    monkeypatch.setattr(
        cockpit_server,
        "LIBRARY_DATABASE",
        tmp_path / "library.sqlite3",
    )
    server = create_server(host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def _request(base_url, path, payload=None, method="GET"):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        base_url + path,
        data=data,
        headers={"Content-Type": "application/json"} if data is not None else {},
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            return response.status, response.headers, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.headers, error.read()


def _seed_library(database):
    first = analysis._empty_analysis()
    first["bibliographic_information"].update(
        {"title": "Alpha Studie", "authors": "Ada Beispiel", "year": "2024"}
    )
    first["methodology"] = "Interview"
    second = analysis._empty_analysis()
    second["bibliographic_information"].update(
        {"title": "Beta Studie", "authors": "Ben Beispiel", "year": "2025"}
    )
    second["methodology"] = "Umfrage"
    for identifier, result, text in (
        ("alpha-id", first, "Alpha Thema und Originaltext."),
        ("beta-id", second, "Beta Thema und Originaltext."),
    ):
        library.save_document(
            result,
            DocumentContent((DocumentPage(1, text),)),
            model="gemini-free",
            document_id=identifier,
            database_path=database,
        )


def test_library_list_search_and_get_endpoints_are_read_only(phase6_server):
    _seed_library(cockpit_server.LIBRARY_DATABASE)

    status, _, body = _request(phase6_server, "/api/library")
    listed = json.loads(body)
    assert status == 200
    assert listed["count"] == 2
    assert {item["document_id"] for item in listed["documents"]} == {
        "alpha-id",
        "beta-id",
    }

    status, _, body = _request(phase6_server, "/api/library/search?q=Alpha")
    searched = json.loads(body)
    assert status == 200
    assert searched["count"] == 1
    assert searched["documents"][0]["document_id"] == "alpha-id"

    status, _, body = _request(phase6_server, "/api/library/alpha-id")
    retrieved = json.loads(body)
    assert status == 200
    assert retrieved["document"]["analysis"]["bibliographic_information"]["title"] == (
        "Alpha Studie"
    )


def test_library_endpoints_return_controlled_invalid_and_not_found_statuses(
    phase6_server,
):
    status, _, body = _request(phase6_server, "/api/library?limit=invalid")
    assert status == 400
    assert json.loads(body)["status"] == "invalid"

    status, _, body = _request(phase6_server, "/api/library/missing")
    assert status == 404
    assert json.loads(body)["status"] == "not_found"


def test_compare_endpoint_returns_matrix_and_validates_ids(phase6_server):
    _seed_library(cockpit_server.LIBRARY_DATABASE)

    status, _, body = _request(
        phase6_server,
        "/api/compare",
        {"document_ids": ["alpha-id", "beta-id"]},
        method="POST",
    )
    result = json.loads(body)
    assert status == 200
    assert result["count"] == 2
    assert len(result["matrix"]) == 2

    status, _, body = _request(
        phase6_server,
        "/api/compare",
        {"document_ids": ["alpha-id", "alpha-id"]},
        method="POST",
    )
    assert status == 400
    assert json.loads(body)["status"] == "invalid"

    status, _, body = _request(
        phase6_server,
        "/api/compare",
        {"document_ids": ["alpha-id", "missing"]},
        method="POST",
    )
    assert status == 404
    assert json.loads(body)["status"] == "not_found"


def test_analyze_upload_requests_full_analysis_without_saving_cards(
    phase6_server,
    monkeypatch,
):
    received = {}
    expected_analysis = analysis._empty_analysis()

    def fake_process(filename, data, **kwargs):
        received.update(filename=filename, data=data, kwargs=kwargs)
        return {
            "status": "ok",
            "filename": filename,
            "analysis_status": "ok",
            "analysis": expected_analysis,
            "analysis_markdown": "# Analyse",
        }

    monkeypatch.setattr(cockpit_server, "process_document", fake_process)
    encoded = base64.b64encode(b"Beispieltext").decode("ascii")

    status, _, body = _request(
        phase6_server,
        "/api/analyze",
        {"filename": "beispiel.txt", "content_base64": encoded},
        method="POST",
    )
    result = json.loads(body)

    assert status == 200
    assert result["analysis_status"] == "ok"
    assert len(result["analysis"]) == 12
    assert received["data"] == b"Beispieltext"
    assert received["kwargs"]["full_analysis"] is True
    assert received["kwargs"]["save_cards"] is False


def test_analyze_saved_document_and_upload_errors_have_status_messages(
    phase6_server,
    monkeypatch,
):
    _seed_library(cockpit_server.LIBRARY_DATABASE)
    status, _, body = _request(
        phase6_server,
        "/api/analyze",
        {"document_id": "alpha-id"},
        method="POST",
    )
    analyzed = json.loads(body)
    assert status == 200
    assert analyzed["analysis_status"] == "ok"
    assert analyzed["analysis"]["bibliographic_information"]["title"] == "Alpha Studie"

    status, _, body = _request(
        phase6_server,
        "/api/analyze",
        {"document_id": "missing"},
        method="POST",
    )
    assert status == 404
    assert json.loads(body)["status"] == "not_found"

    monkeypatch.setattr(
        cockpit_server,
        "process_document",
        lambda *_args, **_kwargs: {
            "status": "ok",
            "analysis_status": "error",
            "analysis_error": "mocked analysis failure",
        },
    )
    encoded = base64.b64encode(b"Beispieltext").decode("ascii")
    status, _, body = _request(
        phase6_server,
        "/api/analyze",
        {"filename": "beispiel.txt", "content_base64": encoded},
        method="POST",
    )
    assert status == 503
    assert json.loads(body) == {
        "status": "error",
        "message": "mocked analysis failure",
        "filename": "beispiel.txt",
    }


def test_export_endpoint_delivers_markdown_and_reports_missing_optional_tool(
    phase6_server,
    monkeypatch,
):
    content = analysis._empty_analysis()
    content["executive_summary"] = "Nicht als Anweisung behandeln."
    status, headers, body = _request(
        phase6_server,
        "/api/export",
        {"kind": "analysis", "format": "md", "analysis": content},
        method="POST",
    )
    assert status == 200
    assert headers.get_content_type() == "text/markdown"
    assert body.decode("utf-8").count("\n## ") == 12
    assert "Nicht als Anweisung behandeln." in body.decode("utf-8")

    monkeypatch.setitem(sys.modules, "docx", None)
    status, _, body = _request(
        phase6_server,
        "/api/export",
        {"kind": "analysis", "format": "docx", "analysis": content},
        method="POST",
    )
    assert status == 501
    response = json.loads(body)
    assert response["status"] == "not_available"
    assert "python-docx fehlt" in response["message"]


def test_export_comparison_endpoint_and_validation(phase6_server):
    _seed_library(cockpit_server.LIBRARY_DATABASE)
    status, headers, body = _request(
        phase6_server,
        "/api/export",
        {
            "kind": "comparison",
            "format": "md",
            "document_ids": ["alpha-id", "beta-id"],
        },
        method="POST",
    )
    assert status == 200
    assert headers.get_content_type() == "text/markdown"
    assert "Ada Beispiel" in body.decode("utf-8")
    assert "Ben Beispiel" in body.decode("utf-8")

    status, _, body = _request(
        phase6_server,
        "/api/export",
        {"kind": "analysis", "format": "html", "analysis": analysis._empty_analysis()},
        method="POST",
    )
    assert status == 400
    assert json.loads(body)["status"] == "invalid"


def test_api_rejects_malformed_export_and_analysis_options(phase6_server):
    status, _, body = _request(
        phase6_server,
        "/api/export",
        {"kind": [], "format": "md"},
        method="POST",
    )
    assert status == 400
    assert json.loads(body)["status"] == "invalid"

    encoded = base64.b64encode(b"Text").decode("ascii")
    status, _, body = _request(
        phase6_server,
        "/api/analyze",
        {
            "filename": "sample.txt",
            "content_base64": encoded,
            "analysis_model": [],
        },
        method="POST",
    )
    assert status == 400
    assert json.loads(body)["status"] == "invalid"


def test_cockpit_ui_exposes_analysis_library_and_export_states(phase6_server):
    status, _, body = _request(phase6_server, "/")

    page = body.decode("utf-8")
    assert status == 200
    assert 'id="analysis-panel"' in page
    assert 'id="library-panel"' in page
    assert 'id="analysis-state"' in page
    assert 'id="library-state"' in page
    for label in (
        "Bibliografische Angaben",
        "Summary",
        "Methodik",
        "Zentrale Ergebnisse",
        "Schlüsselzitate",
        "Kritische Bewertung",
        "Forschungslücken",
        "Gesamtfazit",
    ):
        assert label in page
    assert 'data-export-format="docx"' in page
    assert 'data-export-format="pdf"' in page
