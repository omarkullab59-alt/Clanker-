import importlib.util
from pathlib import Path

ROOT = Path(__file__).parents[1]
SCRIPT = ROOT / "skills/studypilot/scripts/studypilot_guard.py"
PATTERNS = ROOT / "skills/studypilot/config/protected_patterns.example.txt"

SPEC = importlib.util.spec_from_file_location("studypilot_guard", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

PATS = MODULE.load_patterns(str(PATTERNS))


def test_blocks_protected_filenames():
    assert MODULE.is_protected("Confidential_Report.pdf", PATS)
    assert MODULE.is_protected("do-not-share-notes.pdf", PATS)
    assert MODULE.is_protected("Interne_Unterlage_internal-only.pdf", PATS)


def test_allows_normal_filenames():
    assert not MODULE.is_protected("sample_lecture.md", PATS)
    assert not MODULE.is_protected("Woche3_Verwaltungsreform.pdf", PATS)


def test_citation_detection():
    assert MODULE.has_citation("NPM verbreitete sich in den 1990ern (Hood 1991).")
    assert MODULE.has_citation("Siehe Quelle [S. 12].")
    assert not MODULE.has_citation("Das gilt allgemein ohne Beleg.")


def test_loads_empty_file_without_patterns(tmp_path):
    patterns_file = tmp_path / "empty.txt"
    patterns_file.write_text("", encoding="utf-8")

    assert MODULE.load_patterns(patterns_file) == []


def test_loads_comments_and_blank_lines(tmp_path):
    patterns_file = tmp_path / "patterns.txt"
    patterns_file.write_text(
        "# Kommentar\n\n  # weiterer Kommentar\nsecret pattern\n",
        encoding="utf-8",
    )

    patterns = MODULE.load_patterns([patterns_file])
    assert len(patterns) == 1
    assert MODULE.is_protected("A_SECRET_PATTERN-file.pdf", patterns)


def test_protected_matching_is_case_insensitive(tmp_path):
    patterns_file = tmp_path / "patterns.txt"
    patterns_file.write_text("restricted\\s+file\n", encoding="utf-8")
    patterns = MODULE.load_patterns(patterns_file)

    assert MODULE.is_protected("RESTRICTED-FILE.pdf", patterns)


def test_loads_multiple_pattern_files(tmp_path):
    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    first.write_text("first pattern\n", encoding="utf-8")
    second.write_text("second pattern\n", encoding="utf-8")

    patterns = MODULE.load_patterns([first, second])
    assert MODULE.is_protected("FIRST_PATTERN.pdf", patterns)
    assert MODULE.is_protected("SECOND_PATTERN.pdf", patterns)
