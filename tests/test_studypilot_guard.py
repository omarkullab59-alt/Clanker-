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
