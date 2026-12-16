import pytest

from scripts import response_cache


@pytest.fixture(autouse=True)
def _isolate_response_cache(tmp_path, monkeypatch):
    """Jeder Test bekommt einen frischen, isolierten Antwort-Cache (kein echtes data/)."""
    monkeypatch.setattr(
        response_cache, "DEFAULT_DB", tmp_path / "response_cache.sqlite3"
    )
