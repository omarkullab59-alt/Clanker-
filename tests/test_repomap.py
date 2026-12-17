import pytest

from skills.code.scripts import repomap as rm


def _fake(files):
    return (lambda root, rel: files[rel]), (lambda root: list(files))


def test_language_for():
    assert rm.language_for("x/y.py") == "python"
    assert rm.language_for("a.js") == "javascript"
    assert rm.language_for("s.sh") == "bash"
    assert rm.language_for("m.c") == "c"
    assert rm.language_for("readme.md") is None


def test_extract_symbols_python():
    code = "def foo():\n    pass\n\nclass Bar:\n    def m(self):\n        pass\n"
    syms = rm.extract_symbols(code, "python")
    assert "foo" in syms and "Bar" in syms and "m" in syms


def test_extract_symbols_python_syntax_error_is_empty():
    assert rm.extract_symbols("def (:", "python") == []


def test_extract_symbols_javascript():
    code = "function foo(){}\nclass Bar{}\nconst baz = () => 1\n"
    syms = rm.extract_symbols(code, "javascript")
    assert {"foo", "Bar", "baz"} <= set(syms)


def test_extract_symbols_bash():
    syms = rm.extract_symbols("greet() {\n  echo hi\n}\n", "bash")
    assert "greet" in syms


def test_extract_symbols_rejects_non_string():
    with pytest.raises(TypeError):
        rm.extract_symbols(123, "python")  # type: ignore[arg-type]


def test_build_repo_map_counts_and_shows():
    files = {"a.py": "def foo():\n    return 1\n", "b.py": "def bar():\n    return 2\n"}
    reader, lister = _fake(files)
    res = rm.build_repo_map("/x", reader=reader, lister=lister)
    assert res["file_count"] == 2
    assert res["shown"] == 2
    assert "a.py" in res["map_text"]


def test_build_repo_map_query_ranks_first():
    files = {
        "unrelated.py": "def other():\n    return 0\n",
        "target.py": "def parser():\n    return 1\n",
    }
    reader, lister = _fake(files)
    res = rm.build_repo_map("/x", query="parser", reader=reader, lister=lister)
    assert res["files"][0]["path"] == "target.py"


def test_build_repo_map_cross_reference_boost():
    # b.bar wird in a.py benutzt -> b.py bekommt Quer-Referenz-Bonus.
    files = {"a.py": "def foo():\n    return bar()\n", "b.py": "def bar():\n    return 1\n"}
    reader, lister = _fake(files)
    res = rm.build_repo_map("/x", reader=reader, lister=lister)
    assert res["files"][0]["path"] == "b.py"


def test_build_repo_map_respects_max_files():
    files = {f"f{i}.py": f"def s{i}():\n    pass\n" for i in range(10)}
    reader, lister = _fake(files)
    res = rm.build_repo_map("/x", reader=reader, lister=lister, max_files=3)
    assert res["file_count"] == 10
    assert res["shown"] == 3
    assert len(res["files"]) == 3


def test_build_repo_map_skips_unknown_extensions():
    files = {"a.py": "def foo():\n    pass\n", "notes.md": "# hallo"}
    # lister liefert beide, aber .md wird ignoriert
    res = rm.build_repo_map(
        "/x", reader=lambda r, rel: files[rel], lister=lambda r: list(files)
    )
    assert res["file_count"] == 1
    assert res["files"][0]["path"] == "a.py"
