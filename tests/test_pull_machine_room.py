from scripts import pull_machine_room as pull


def test_narrow_models_are_task_kis_not_llms():
    models = pull.narrow_models()
    sections = {m["section"] for m in models}
    assert "embedding" in sections and "reranker" in sections
    assert "llm_worker" not in sections and "code_worker" not in sections


def test_narrow_models_have_license():
    assert all(m["license"] for m in pull.narrow_models())


def test_most_narrow_models_have_hf_repo():
    models = pull.narrow_models()
    with_repo = [m for m in models if m.get("hf_repo")]
    assert len(with_repo) >= 4


def test_format_list_mentions_models():
    text = pull.format_list(pull.narrow_models())
    assert "all-MiniLM-L6-v2" in text
    assert "keine LLMs" in text


def test_main_list_mode_runs(capsys):
    code = pull.main(["--list"])
    assert code == 0
    out = capsys.readouterr().out
    assert "Maschinenraum-Modelle" in out


def test_download_without_hf_hub_returns_error(tmp_path, monkeypatch):
    import builtins

    real_import = builtins.__import__

    def fake_import(name, *a, **k):
        if name == "huggingface_hub":
            raise ImportError("nicht installiert")
        return real_import(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    code = pull.download(tmp_path, pull.narrow_models())
    assert code == 2
