import json

from scripts import cockpit_server
from scripts.cockpit_server import iter_sse_deltas, stream_litellm


def _sse(*objs):
    lines = []
    for obj in objs:
        lines.append(("data: " + json.dumps(obj)).encode("utf-8"))
        lines.append(b"")
    lines.append(b"data: [DONE]")
    return lines


def test_iter_sse_deltas_extracts_content_in_order():
    lines = _sse(
        {"choices": [{"delta": {"content": "Hallo"}}]},
        {"choices": [{"delta": {"content": " Welt"}}]},
    )
    assert list(iter_sse_deltas(lines)) == ["Hallo", " Welt"]


def test_iter_sse_deltas_skips_noise_and_stops_on_done():
    lines = [
        b": kommentar",
        b"",
        b"data: kein-json",
        b'data: {"choices": [{"delta": {}}]}',
        b'data: {"choices": [{"delta": {"content": "X"}}]}',
        b"data: [DONE]",
        b'data: {"choices": [{"delta": {"content": "NACH-DONE"}}]}',
    ]
    assert list(iter_sse_deltas(lines)) == ["X"]


class _FakeStream:
    def __init__(self, lines):
        self._lines = lines

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def __iter__(self):
        return iter(self._lines)


def test_stream_litellm_yields_deltas(monkeypatch):
    lines = [
        b'data: {"choices": [{"delta": {"content": "A"}}]}',
        b'data: {"choices": [{"delta": {"content": "B"}}]}',
        b"data: [DONE]",
    ]
    monkeypatch.setattr(
        cockpit_server, "_open_upstream", lambda request, timeout=60.0: _FakeStream(lines)
    )
    assert list(stream_litellm("frage")) == ["A", "B"]
