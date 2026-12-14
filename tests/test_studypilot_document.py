from pathlib import Path

from skills.studypilot.scripts.document import extract_text


def test_extract_text_reads_markdown_and_text_as_utf8(tmp_path):
    contents = "Grüße aus Köln: Äpfel und Überblicke."
    for suffix in (".md", ".txt"):
        path = tmp_path / f"demo{suffix}"
        path.write_text(contents, encoding="utf-8")

        assert extract_text(path) == contents


def test_unknown_format_returns_docling_hint_without_opening_file(tmp_path):
    result = extract_text(tmp_path / "not-present.docx")

    assert result == "backend <docling> nicht installiert"


def test_missing_pdf_returns_file_hint(tmp_path):
    missing = tmp_path / "missing.pdf"

    assert extract_text(missing) == f"datei nicht gefunden: {missing}"


def test_image_format_returns_tesseract_hint(tmp_path):
    assert extract_text(tmp_path / "scan.PNG") == "backend <tesseract> nicht installiert"


def test_explicit_unavailable_backend_returns_clear_hint(tmp_path):
    assert extract_text(Path(tmp_path / "notes.md"), backend="docling") == (
        "backend <docling> nicht installiert"
    )


def test_missing_markdown_returns_clear_file_hint(tmp_path):
    missing = tmp_path / "missing.md"

    assert extract_text(missing) == f"datei nicht gefunden: {missing}"


def test_optional_backends_are_listed_without_active_installer_commands():
    repository = Path(__file__).parents[1]
    requirements = (repository / "requirements-optional.txt").read_text(
        encoding="utf-8"
    )
    installer = (repository / "scripts/install.sh").read_text(encoding="utf-8")
    optional_section = installer.split(
        "# Optionale Tools (manuell, auf dem Server):", maxsplit=1
    )[1]

    assert "docling" in requirements
    assert "pytesseract" in requirements
    assert "ocrmypdf" in requirements
    assert "libretranslate-client" in requirements
    assert all(
        not line.strip() or line.lstrip().startswith("#")
        for line in optional_section.splitlines()
    )
