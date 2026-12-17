import pytest

from scripts import machine_room as mr

_EXPECTED = {
    "embedding",
    "reranker",
    "classifier",
    "ner",
    "llm_worker",
    "code_worker",
    "stt",
    "tts",
}


def test_manifest_loads_and_has_sections():
    manifest = mr.load_manifest()
    assert _EXPECTED <= set(mr.sections(manifest))


def test_every_section_has_a_resolvable_default():
    manifest = mr.load_manifest()
    for section in mr.sections(manifest):
        default = mr.default_for(section, manifest)
        assert default is not None, f"{section} ohne auflösbaren default"
        assert default.get("name")
        assert default.get("license"), f"{section}-default ohne Lizenz"


def test_options_for_known_section():
    opts = mr.options_for("embedding")
    assert len(opts) >= 3
    assert all("name" in o and "license" in o for o in opts)


def test_unknown_section_raises():
    with pytest.raises(mr.MachineRoomError):
        mr.options_for("nichtexistent")
    with pytest.raises(mr.MachineRoomError):
        mr.default_for("nichtexistent")


def test_summary_shape():
    s = mr.summary()
    assert s["embedding"]["default"] == "all-MiniLM-L6-v2"
    assert s["llm_worker"]["candidates"] >= 3


def test_load_manifest_invalid(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("nur: text\n", encoding="utf-8")
    with pytest.raises(mr.MachineRoomError):
        mr.load_manifest(bad)


def test_load_manifest_missing(tmp_path):
    with pytest.raises(mr.MachineRoomError):
        mr.load_manifest(tmp_path / "fehlt.yaml")


def test_sections_of_kind_narrow_excludes_llms():
    narrow = mr.sections_of_kind("narrow")
    llm = mr.sections_of_kind("llm")
    assert {"embedding", "reranker", "classifier", "ner", "stt", "tts"} <= set(narrow)
    assert "llm_worker" in llm and "code_worker" in llm
    assert set(narrow).isdisjoint(llm)
