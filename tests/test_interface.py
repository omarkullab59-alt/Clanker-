import threading
import urllib.error
import urllib.request

import pytest

from scripts import cockpit_server
from scripts.cockpit_server import (
    cockpit_chat,
    cockpit_status,
    create_server,
)
from scripts.voice_pipeline import voice_pipeline_plan


def test_cockpit_status_reports_only_known_values(monkeypatch):
    monkeypatch.setattr(cockpit_server, "llm_enabled", lambda: False)
    monkeypatch.setattr(cockpit_server, "web_enabled", lambda: False)
    status = cockpit_status()

    assert status["model"] is None
    assert status["model_configured"] is False
    assert status["fallback"] is None
    assert status["fallback_status"] == "unknown"
    assert status["network_status"] == "not_checked"
    assert status["web_search_configured"] is False
    assert status["upload_available"] is True
    assert status["upload_max_bytes"] == cockpit_server.MAX_UPLOAD_BYTES
    assert status["state"] == "idle"


def test_cockpit_status_reports_configured_model_and_web_search(monkeypatch):
    monkeypatch.setattr(cockpit_server, "llm_enabled", lambda: True)
    monkeypatch.setattr(cockpit_server, "web_enabled", lambda: True)
    monkeypatch.setattr(cockpit_server, "LLM_MODEL", "free-model")

    status = cockpit_status()

    assert status["provider"] == "litellm"
    assert status["model"] == "free-model"
    assert status["model_configured"] is True
    assert status["web_search_configured"] is True


@pytest.mark.parametrize(
    "message",
    ["lösche die Datei", "delete the file", "rm -rf /tmp/example", "deploy public_port"],
)
def test_cockpit_chat_requires_confirmation_for_sensitive_requests(message):
    result = cockpit_chat(message)

    assert result["status"] == "needs_confirmation"
    assert result["state"] == "alert"


def test_cockpit_chat_rejects_empty_and_reports_missing_model(monkeypatch):
    monkeypatch.setattr(cockpit_server, "llm_enabled", lambda: False)
    assert cockpit_chat("  ")["status"] == "invalid"
    result = cockpit_chat("Zeige den Status")
    assert result["status"] == "unavailable"
    assert "Kein KI-Modell" in result["reply"]
    assert "nicht ausgeführt" in result["reply"]


def test_cockpit_server_rejects_non_loopback_bind():
    with pytest.raises(ValueError, match="127.0.0.1"):
        create_server(host="0.0.0.0", port=18790)


def test_cockpit_http_status_and_chat_smoke(monkeypatch):
    monkeypatch.setattr(cockpit_server, "llm_enabled", lambda: False)
    server = create_server(host="127.0.0.1", port=18791)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with urllib.request.urlopen("http://127.0.0.1:18791/api/status", timeout=2) as response:
            assert response.status == 200
            assert b'"network_status": "not_checked"' in response.read()

        request = urllib.request.Request(
            "http://127.0.0.1:18791/api/chat",
            data=b'{"message":"Status anzeigen"}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request, timeout=2)
        assert error.value.code == 503
        assert b'"status": "unavailable"' in error.value.read()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_cockpit_chat_uses_litellm_when_enabled(monkeypatch):
    monkeypatch.setattr(cockpit_server, "llm_enabled", lambda: True)
    monkeypatch.setattr(
        cockpit_server, "ask_litellm", lambda message, timeout=30.0: "ECHTE ANTWORT"
    )
    result = cockpit_server.cockpit_chat("Was ist Public Management?")
    assert result["status"] == "ok"
    assert result["reply"] == "ECHTE ANTWORT"
    assert result["source"] == "litellm"


def test_cockpit_chat_gate_blocks_before_llm_call(monkeypatch):
    called = {"n": 0}

    def must_not_run(message, timeout=30.0):
        called["n"] += 1
        return "darf nicht passieren"

    monkeypatch.setattr(cockpit_server, "llm_enabled", lambda: True)
    monkeypatch.setattr(cockpit_server, "ask_litellm", must_not_run)
    result = cockpit_server.cockpit_chat("lösche alles")
    assert result["status"] == "needs_confirmation"
    assert called["n"] == 0


def test_cockpit_chat_reports_unreachable_motor(monkeypatch):
    def boom(message, timeout=30.0):
        raise urllib.error.URLError("down")

    monkeypatch.setattr(cockpit_server, "llm_enabled", lambda: True)
    monkeypatch.setattr(cockpit_server, "ask_litellm", boom)
    result = cockpit_server.cockpit_chat("Status?")
    assert result["status"] == "error"
    assert result["state"] == "alert"
    assert "nicht erreichbar" in result["reply"]
    assert "nicht ausgeführt" in result["reply"]


def test_voice_pipeline_is_a_host_only_dry_run():
    plan = voice_pipeline_plan(providers=["free-model"])

    assert plan["status"] == "dry_run"
    assert plan["stages"] == [
        "wake_word",
        "whisper_stt",
        "litellm_llm",
        "piper_tts",
    ]
    assert plan["host_only"] is True
    assert plan["network_actions"] == 0
    assert plan["audio_actions"] == 0


def test_process_document_summarizes_text(monkeypatch):
    monkeypatch.setattr(
        cockpit_server,
        "summarize_document",
        lambda text: "Zusammenfassung.\nDemokratie: Herrschaft des Volkes\nGewaltenteilung: Trennung der Staatsgewalten",
    )
    data = b"Public Management ist ein Fach. (Hood 1991)"
    result = cockpit_server.process_document("vorlesung.txt", data)
    assert result["status"] == "ok"
    assert result["filename"] == "vorlesung.txt"
    assert result["citation_status"] in ("zitat_vorhanden", "unbestätigt")
    assert len(result["cards"]) == 2
    assert "Demokratie" in result["cards_tsv"]


def test_process_document_can_add_full_analysis_without_changing_cards(
    tmp_path,
    monkeypatch,
):
    original_named_temporary_file = cockpit_server.tempfile.NamedTemporaryFile

    def project_temp_file(**kwargs):
        kwargs["dir"] = tmp_path
        return original_named_temporary_file(**kwargs)

    monkeypatch.setattr(
        cockpit_server.tempfile,
        "NamedTemporaryFile",
        project_temp_file,
    )
    monkeypatch.setattr(cockpit_server, "summarize_document", lambda _text: "Begriff: Erklärung")
    from skills.studypilot.scripts import pipeline

    monkeypatch.setattr(
        pipeline,
        "analyze_extracted_document",
        lambda _document, llm_call=None, model="gemini-free": {
            "overall_conclusion": "Beispiel-Fazit."
        },
    )
    monkeypatch.setattr(pipeline.analysis, "to_markdown", lambda _result: "# Analyse")

    result = cockpit_server.process_document(
        "example.txt",
        b"Beispielinhalt.",
        full_analysis=True,
        analysis_llm=lambda _prompt: "mock",
    )

    assert result["status"] == "ok"
    assert result["cards"] == [("Was bedeutet Begriff?", "Erklärung")]
    assert result["analysis_status"] == "ok"
    assert result["analysis"]["overall_conclusion"] == "Beispiel-Fazit."


def test_process_document_reports_unsupported_without_crash(tmp_path, monkeypatch):
    original_named_temporary_file = cockpit_server.tempfile.NamedTemporaryFile

    def project_temp_file(**kwargs):
        kwargs["dir"] = tmp_path
        return original_named_temporary_file(**kwargs)

    monkeypatch.setattr(
        cockpit_server.tempfile,
        "NamedTemporaryFile",
        project_temp_file,
    )

    result = cockpit_server.process_document("scan.png", b"\x89PNG")

    assert result["status"] == "error"
    assert "backend" in result["message"]


def test_card_store_roundtrip_and_tsv(tmp_path, monkeypatch):
    monkeypatch.setattr(cockpit_server, "CARDS_FILE", tmp_path / "cards.json")
    assert cockpit_server.load_cards() == []
    cockpit_server.add_cards([["Demokratie", "Herrschaft des Volkes"], ["Gewaltenteilung", "Trennung"]])
    cards = cockpit_server.load_cards()
    assert len(cards) == 2
    assert "Demokratie\tHerrschaft des Volkes" in cockpit_server.cards_to_tsv(cards)


def test_web_answer_without_key(monkeypatch):
    monkeypatch.setattr(cockpit_server, "web_enabled", lambda: False)
    result = cockpit_server.web_answer("wetter konstanz")
    assert result["status"] == "error"
    assert "BRAVE" in result["reply"]


def test_web_answer_with_results(monkeypatch):
    monkeypatch.setattr(cockpit_server, "web_enabled", lambda: True)
    monkeypatch.setattr(
        cockpit_server, "web_search",
        lambda q, count=5: [{"title": "Konstanz", "url": "https://example.org", "description": "Infos"}],
    )
    monkeypatch.setattr(cockpit_server, "llm_enabled", lambda: True)
    monkeypatch.setattr(cockpit_server, "ask_litellm", lambda p, timeout=60.0: "Kurze Antwort [1]")
    result = cockpit_server.web_answer("was ist konstanz")
    assert result["status"] == "ok"
    assert result["reply"] == "Kurze Antwort [1]"
    assert result["sources"][0]["url"] == "https://example.org"
