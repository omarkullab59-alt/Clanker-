import io
import json

import pytest

from scripts import local_models as lm


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()
        return False


def _opener_returning(payload):
    def opener(request, timeout=5.0):
        return _Resp(json.dumps(payload).encode("utf-8"))

    return opener


def _opener_raising(exc):
    def opener(request, timeout=5.0):
        raise exc

    return opener


def test_base_url_default(monkeypatch):
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    assert lm.base_url() == "http://127.0.0.1:11434"


def test_base_url_from_env(monkeypatch):
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434/")
    assert lm.base_url() == "http://localhost:11434"


def test_ensure_loopback_accepts_localhost():
    assert lm.ensure_loopback("http://127.0.0.1:11434").endswith("11434")
    assert lm.ensure_loopback("http://localhost:1234")


def test_ensure_loopback_rejects_remote():
    with pytest.raises(lm.LocalModelError):
        lm.ensure_loopback("http://10.0.0.5:11434")


def test_list_local_models_rejects_remote_base(monkeypatch):
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://10.0.0.5:11434")
    with pytest.raises(lm.LocalModelError):
        lm.list_local_models(opener=_opener_returning({"models": []}))


def test_list_local_models_parses(monkeypatch):
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    payload = {"models": [{"name": "llama3.2:3b"}, {"name": "qwen2.5:3b"}, {"bad": 1}]}
    names = lm.list_local_models(opener=_opener_returning(payload))
    assert names == ["llama3.2:3b", "qwen2.5:3b"]


def test_list_local_models_unreachable_returns_empty():
    names = lm.list_local_models(opener=_opener_raising(OSError("refused")))
    assert names == []


def test_local_available(monkeypatch):
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    assert lm.local_available(opener=_opener_returning({"models": [{"name": "x"}]})) is True
    assert lm.local_available(opener=_opener_returning({"models": []})) is False


def test_pick_small_model_prefers_small():
    assert lm.pick_small_model(["codellama:70b", "qwen2.5:3b"]) == "qwen2.5:3b"
    assert lm.pick_small_model(["something:7b"]) == "something:7b"
    assert lm.pick_small_model([]) is None


def test_local_configured(monkeypatch):
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    assert lm.local_configured() is False
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    assert lm.local_configured() is True


def test_summary_no_network(monkeypatch):
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    s = lm.summary()
    assert s["role"] == "fallback"
    assert s["loopback"] is True
    assert s["configured"] is False
