from scripts import response_cache


def test_make_key_is_stable_and_distinct():
    k1 = response_cache.make_key("groq-free", "sys", "hallo")
    k2 = response_cache.make_key("groq-free", "sys", "hallo")
    k3 = response_cache.make_key("gemini-free", "sys", "hallo")
    assert k1 == k2
    assert k1 != k3


def test_store_and_lookup_roundtrip(tmp_path):
    db = tmp_path / "rc.sqlite3"
    assert response_cache.lookup("m", None, "frage", db_path=db) is None
    response_cache.store("m", None, "frage", "antwort", db_path=db)
    assert response_cache.lookup("m", None, "frage", db_path=db) == "antwort"


def test_lookup_miss_on_different_inputs(tmp_path):
    db = tmp_path / "rc.sqlite3"
    response_cache.store("m", "sys", "frage", "antwort", db_path=db)
    assert response_cache.lookup("m", "sys", "andere frage", db_path=db) is None
    assert response_cache.lookup("anderes-modell", "sys", "frage", db_path=db) is None


def test_ttl_expiry(tmp_path):
    db = tmp_path / "rc.sqlite3"
    response_cache.store("m", None, "frage", "antwort", db_path=db, now=1000.0)
    # innerhalb der TTL -> Treffer
    assert (
        response_cache.lookup("m", None, "frage", db_path=db, ttl_seconds=100, now=1050.0)
        == "antwort"
    )
    # nach der TTL -> Miss
    assert (
        response_cache.lookup("m", None, "frage", db_path=db, ttl_seconds=100, now=2000.0)
        is None
    )


def test_empty_reply_is_not_cached(tmp_path):
    db = tmp_path / "rc.sqlite3"
    assert response_cache.store("m", None, "frage", "   ", db_path=db) is False
    assert response_cache.lookup("m", None, "frage", db_path=db) is None


def test_clear(tmp_path):
    db = tmp_path / "rc.sqlite3"
    response_cache.store("m", None, "frage", "antwort", db_path=db)
    response_cache.clear(db_path=db)
    assert response_cache.lookup("m", None, "frage", db_path=db) is None


# --- Integration: ask_litellm nutzt den Cache --------------------------------

import json

from scripts import cockpit_server


class _FakeResponse:
    def __init__(self, body: bytes):
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return self._body


def test_ask_litellm_uses_cache(monkeypatch):
    calls = {"n": 0}

    def fake_open(request, timeout=30.0):
        calls["n"] += 1
        return _FakeResponse(
            json.dumps({"choices": [{"message": {"content": "geantwortet"}}]}).encode("utf-8")
        )

    monkeypatch.setattr(cockpit_server, "_open_upstream", fake_open)

    assert cockpit_server.ask_litellm("frage X", model="groq-free") == "geantwortet"
    assert cockpit_server.ask_litellm("frage X", model="groq-free") == "geantwortet"
    assert calls["n"] == 1  # zweiter Aufruf aus dem Cache

    cockpit_server.ask_litellm("frage Y", model="groq-free")
    assert calls["n"] == 2  # andere Nachricht -> erneut Upstream

    cockpit_server.ask_litellm("frage X", model="groq-free", use_cache=False)
    assert calls["n"] == 3  # Cache umgangen
