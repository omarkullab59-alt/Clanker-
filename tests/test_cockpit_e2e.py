"""End-to-End-Tests echter Nutzerabläufe über den laufenden Cockpit-HTTP-Server.

Testet nicht nur, dass der Server startet, sondern dass die wesentlichen
Abläufe (Seite ausliefern, Status, Chat-Gate, Upload-Verdrahtung, Websuche,
Karten, Fehlerpfade) über echte HTTP-Anfragen funktionieren.
"""

import base64
import json
import socket
import threading
import urllib.error
import urllib.request

import pytest

from scripts import cockpit_server
from scripts.cockpit_server import create_server


def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture
def base_url():
    server = create_server(host="127.0.0.1", port=_free_port())
    port = server.server_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def _get(url):
    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8")


def _post(url, payload, raw=None):
    data = raw if raw is not None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8")


def test_index_page_is_served(base_url):
    status, body = _get(base_url + "/")
    assert status == 200
    assert "CLANKER" in body
    assert 'id="msgs"' in body


def test_status_reports_real_fields(base_url):
    status, body = _get(base_url + "/api/status")
    assert status == 200
    data = json.loads(body)
    assert data["gateway"] == "127.0.0.1:18789"
    assert data["upload"] is True
    assert isinstance(data["cards"], int)
    assert data["network"] is False


def test_chat_sensitive_request_is_gated_over_http(base_url):
    status, body = _post(base_url + "/api/chat", {"message": "lösche alles"})
    assert status == 200
    data = json.loads(body)
    assert data["status"] == "needs_confirmation"
    assert data["state"] == "alert"


def test_chat_invalid_json_returns_400(base_url):
    status, _ = _post(base_url + "/api/chat", None, raw=b"kein-json")
    assert status == 400


def test_unknown_route_returns_404(base_url):
    status, _ = _get(base_url + "/api/gibt-es-nicht")
    assert status == 404


def test_upload_requires_fields(base_url):
    status, body = _post(base_url + "/api/upload", {"filename": "t.txt"})
    assert status == 400
    assert json.loads(body)["status"] == "invalid"


def test_upload_rejects_invalid_base64(base_url):
    status, body = _post(
        base_url + "/api/upload", {"filename": "t.txt", "content_base64": "###"}
    )
    assert status == 400
    assert json.loads(body)["status"] == "invalid"


def test_upload_wiring_calls_process_document(base_url, monkeypatch):
    def fake_process(name, data, *args, **kwargs):
        assert data == b"Hallo Welt"
        return {
            "status": "ok",
            "filename": name,
            "summary": "Zusammenfassung",
            "cards": [["Frage", "Antwort"]],
            "cards_tsv": "Frage\tAntwort",
            "citation_status": "geprüft",
        }

    monkeypatch.setattr(cockpit_server, "process_document", fake_process)
    b64 = base64.b64encode(b"Hallo Welt").decode("ascii")
    status, body = _post(
        base_url + "/api/upload", {"filename": "t.txt", "content_base64": b64}
    )
    assert status == 200
    data = json.loads(body)
    assert data["status"] == "ok"
    assert data["filename"] == "t.txt"
    assert data["cards"] == [["Frage", "Antwort"]]


def test_web_requires_query(base_url):
    status, body = _post(base_url + "/api/web", {"query": "   "})
    assert status == 400
    assert json.loads(body)["status"] == "invalid"


def test_web_without_key_is_graceful(base_url, monkeypatch):
    monkeypatch.setattr(cockpit_server, "web_enabled", lambda: False)
    status, body = _post(base_url + "/api/web", {"query": "Testfrage"})
    # Nicht eingerichtet -> ehrlicher Fehler mit 503 (kein vorgetäuschter Erfolg).
    assert status == 503
    data = json.loads(body)
    assert data["status"] == "error"
    assert data["sources"] == []
    assert "BRAVE_API_KEY" in data["message"]


def test_cards_endpoints_roundtrip(base_url, monkeypatch, tmp_path):
    cards_file = tmp_path / "cards.json"
    cards_file.write_text(json.dumps([["Was ist X?", "X ist Y"]]), encoding="utf-8")
    monkeypatch.setattr(cockpit_server, "CARDS_FILE", cards_file)

    status, body = _get(base_url + "/api/cards")
    assert status == 200
    data = json.loads(body)
    assert data["status"] == "ok"
    assert data["cards"] == [["Was ist X?", "X ist Y"]]

    status, tsv = _get(base_url + "/api/cards.tsv")
    assert status == 200
    assert "Was ist X?" in tsv


def test_chat_stream_sensitive_is_gated(base_url):
    status, body = _post(base_url + "/api/chat/stream", {"message": "lösche alles"})
    assert status == 200
    assert "needs_confirmation" in body
    assert "done" in body


def test_chat_stream_stub_without_llm(base_url):
    status, body = _post(base_url + "/api/chat/stream", {"message": "hallo welt"})
    assert status == 200
    assert "stub" in body
    assert "done" in body


def test_chat_stream_streams_deltas(base_url, monkeypatch):
    monkeypatch.setattr(cockpit_server, "llm_enabled", lambda: True)
    monkeypatch.setattr(
        cockpit_server, "stream_litellm", lambda *a, **k: iter(["Hal", "lo"])
    )
    status, body = _post(base_url + "/api/chat/stream", {"message": "frage-stream-xyz"})
    assert status == 200
    assert '"text": "Hal"' in body
    assert '"text": "lo"' in body
    assert '"source": "litellm"' in body


def test_knowledge_endpoint_requires_query(base_url):
    status, body = _post(base_url + "/api/knowledge", {"query": "   "})
    assert status == 400
    assert json.loads(body)["status"] == "invalid"


def test_knowledge_endpoint_returns_result(base_url, monkeypatch):
    monkeypatch.setattr(
        cockpit_server,
        "cockpit_knowledge",
        lambda q: {
            "status": "ok", "source": "wikipedia", "query": q, "title": "X",
            "summary": "Kurz.", "url": "https://de.wikipedia.org/wiki/X", "results": [],
        },
    )
    status, body = _post(base_url + "/api/knowledge", {"query": "testbegriff"})
    assert status == 200
    data = json.loads(body)
    assert data["status"] == "ok"
    assert data["summary"] == "Kurz."


def test_knowledge_endpoint_error_is_503(base_url, monkeypatch):
    monkeypatch.setattr(
        cockpit_server,
        "cockpit_knowledge",
        lambda q: {"status": "error", "results": [], "message": "nicht erreichbar"},
    )
    status, _ = _post(base_url + "/api/knowledge", {"query": "x"})
    assert status == 503


def test_papers_endpoint_validates_query(base_url):
    for query in ("   ", 42, "x" * 1001):
        status, body = _post(base_url + "/api/papers", {"query": query})
        assert status == 400
        assert json.loads(body)["status"] == "invalid"


def test_papers_endpoint_returns_linked_results(base_url, monkeypatch):
    monkeypatch.setattr(
        cockpit_server,
        "cockpit_papers",
        lambda query: {
            "status": "ok",
            "query": query,
            "results": [
                {
                    "title": "Open Science",
                    "authors": ["Ada Example"],
                    "year": 2024,
                    "doi": "10.1234/example",
                    "url": "https://arxiv.org/abs/2401.01234",
                    "abstract": "An example abstract.",
                }
            ],
        },
    )
    status, body = _post(base_url + "/api/papers", {"query": "open science"})

    assert status == 200
    result = json.loads(body)
    assert result["status"] == "ok"
    assert result["results"][0]["url"].startswith("https://")
    assert result["results"][0]["doi"] == "10.1234/example"


def test_papers_endpoint_reports_unavailable_sources_as_503(base_url, monkeypatch):
    monkeypatch.setattr(
        cockpit_server,
        "cockpit_papers",
        lambda _query: {
            "status": "error",
            "results": [],
            "message": "arXiv oder OpenAlex gerade nicht erreichbar.",
        },
    )
    status, body = _post(base_url + "/api/papers", {"query": "open science"})

    assert status == 503
    assert json.loads(body)["status"] == "error"
    assert json.loads(body)["results"] == []


def test_papers_button_is_available_in_the_cockpit(base_url):
    status, body = _get(base_url + "/")

    assert status == 200
    assert 'id="papersbtn"' in body
    assert "Wissenschaftliche Paper suchen" in body


def test_code_endpoint_requires_task_or_code(base_url):
    status, _ = _post(base_url + "/api/code", {})
    assert status == 400


def test_code_endpoint_generate_is_gated(base_url, monkeypatch):
    monkeypatch.setattr(
        cockpit_server,
        "cockpit_code",
        lambda task=None, code=None, language=None, allow_run=False: {
            "status": "ok",
            "language": "python",
            "task": task,
            "code": "print(1)",
            "execution": {"status": "needs_confirmation", "safety": {"blocked": False, "findings": []}},
        },
    )
    status, body = _post(base_url + "/api/code", {"task": "sag hallo"})
    assert status == 200
    data = json.loads(body)
    assert data["execution"]["status"] == "needs_confirmation"
    assert "stdout" not in data["execution"]


def test_code_endpoint_runs_exact_code_when_confirmed(base_url):
    status, body = _post(
        base_url + "/api/code",
        {"code": "print(6*7)", "language": "python", "allow_run": True},
    )
    assert status == 200
    data = json.loads(body)
    assert data["execution"]["status"] == "ok"
    assert data["execution"]["stdout"].strip() == "42"


def test_code_endpoint_blocks_dangerous_code(base_url):
    status, body = _post(
        base_url + "/api/code",
        {"code": "import os\nos.system('echo hi')", "language": "python", "allow_run": True},
    )
    assert status == 200
    data = json.loads(body)
    assert data["execution"]["status"] == "blocked"


def test_mns_endpoint_requires_task(base_url):
    status, _ = _post(base_url + "/api/mns", {})
    assert status == 400


def test_mns_endpoint_runs(base_url, monkeypatch):
    monkeypatch.setattr(
        cockpit_server,
        "cockpit_mns",
        lambda task: {
            "status": "ok",
            "mode": "breadth",
            "output": "ergebnis",
            "verification": {"ok": True, "unit": True, "integration": True, "final": True},
            "trace": [{"stage": "classify", "mode": "breadth", "subtasks": 2}],
        },
    )
    status, body = _post(base_url + "/api/mns", {"task": "1. a\n2. b"})
    assert status == 200
    data = json.loads(body)
    assert data["mode"] == "breadth"
    assert data["output"] == "ergebnis"


def test_index_has_mns_button(base_url):
    status, body = _get(base_url + "/")
    assert status == 200
    assert 'id="mnsbtn"' in body


def test_health_endpoint_runs(base_url):
    status, body = _get(base_url + "/api/health")
    assert status == 200
    data = json.loads(body)
    assert data["verdict"] in {"ok", "degraded", "broken", "unknown"}
    names = {c["name"] for c in data["checks"]}
    assert {"motor", "web", "module"} <= names
    # Kernmodule müssen importierbar sein -> module-Check ok.
    module = next(c for c in data["checks"] if c["name"] == "module")
    assert module["ok"] is True


def test_index_has_health_button(base_url):
    status, body = _get(base_url + "/")
    assert status == 200
    assert 'id="healthbtn"' in body
