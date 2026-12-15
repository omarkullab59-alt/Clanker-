import sys
import types
import zipfile
from pathlib import Path

import pytest

from skills.studypilot.scripts.document import (
    DocumentPage,
    chunk_document,
    extract_document,
    extract_text,
)


def _install_fake_pypdf(monkeypatch, text_by_source):
    class FakePage:
        def __init__(self, text):
            self.text = text

        def extract_text(self):
            return self.text

    class FakeReader:
        def __init__(self, source):
            if hasattr(source, "read"):
                key = source.read()
                source.seek(0)
            else:
                key = Path(source).read_bytes()
            self.pages = [FakePage(text) for text in text_by_source[key]]

    monkeypatch.setitem(sys.modules, "pypdf", types.SimpleNamespace(PdfReader=FakeReader))


def _install_fake_docx(monkeypatch, blocks):
    class ParagraphTag:
        def __init__(self, text, style_name="", page_break=False):
            self.text = text
            self.style_name = style_name
            self.page_break = page_break

        def xpath(self, _query):
            return [object()] if self.page_break else []

    class TableTag:
        def __init__(self, rows):
            self.rows = rows

    class FakeParagraph:
        def __init__(self, element, _document):
            self.text = element.text
            self._p = element
            self.style = types.SimpleNamespace(name=element.style_name)

    class FakeTable:
        def __init__(self, element, _document):
            self.rows = [
                types.SimpleNamespace(
                    cells=[types.SimpleNamespace(text=value) for value in row]
                )
                for row in element.rows
            ]

    class FakeDocument:
        def __init__(self):
            self.element = types.SimpleNamespace(
                body=types.SimpleNamespace(iterchildren=lambda: iter(blocks))
            )

    package = types.ModuleType("docx")
    package.Document = lambda _path: FakeDocument()
    modules = {
        "docx": package,
        "docx.oxml": types.ModuleType("docx.oxml"),
        "docx.oxml.table": types.SimpleNamespace(CT_Tbl=TableTag),
        "docx.oxml.text": types.ModuleType("docx.oxml.text"),
        "docx.oxml.text.paragraph": types.SimpleNamespace(CT_P=ParagraphTag),
        "docx.table": types.SimpleNamespace(Table=FakeTable),
        "docx.text": types.ModuleType("docx.text"),
        "docx.text.paragraph": types.SimpleNamespace(Paragraph=FakeParagraph),
    }
    for name, module in modules.items():
        monkeypatch.setitem(sys.modules, name, module)
    return ParagraphTag, TableTag


def test_extract_text_reads_markdown_and_text_as_utf8(tmp_path):
    contents = "Grüße aus Köln: Äpfel und Überblicke."
    for suffix in (".md", ".txt"):
        path = tmp_path / f"demo{suffix}"
        path.write_text(contents, encoding="utf-8")

        assert extract_text(path) == contents


def test_unknown_format_returns_docling_hint(tmp_path):
    path = tmp_path / "notes.csv"
    path.write_text("a,b", encoding="utf-8")

    assert extract_text(path) == "backend <docling> nicht installiert"


def test_missing_pdf_returns_file_hint(tmp_path):
    missing = tmp_path / "missing.pdf"

    assert extract_text(missing) == f"datei nicht gefunden: {missing}"


def test_explicit_unavailable_backend_returns_clear_hint(tmp_path):
    path = tmp_path / "notes.md"
    path.write_text("text", encoding="utf-8")

    assert extract_text(path, backend="docling") == (
        "backend <docling> nicht installiert"
    )


def test_invalid_utf8_is_marked_without_reconstruction(tmp_path):
    path = tmp_path / "broken.txt"
    path.write_bytes(b"\xff")

    result = extract_text(path)

    assert "nicht gültiges UTF-8" in result
    assert "rekonstruiert" in result


def test_pdf_text_preserves_page_numbers_and_marks_layout_uncertainty(
    tmp_path, monkeypatch
):
    source = tmp_path / "text.pdf"
    source.write_bytes(b"text-pdf")
    _install_fake_pypdf(monkeypatch, {b"text-pdf": ["Seite eins", "Seite zwei"]})

    result = extract_document(source)

    assert [page.page_number for page in result.pages] == [1, 2]
    assert "[Seite 1]\nSeite eins" in result.text
    assert "[Seite 2]\nSeite zwei" in result.text
    assert "PDF-Struktur" in result.text
    assert "bildbasiert" not in result.text


def test_scanned_pdf_uses_ocr_fallback_and_marks_ocr_uncertainty(
    tmp_path, monkeypatch
):
    source = tmp_path / "scan.pdf"
    source.write_bytes(b"scan-pdf")
    _install_fake_pypdf(
        monkeypatch,
        {b"scan-pdf": [""], b"ocr-result": ["erkannter Text"]},
    )

    ocr_module = types.ModuleType("ocrmypdf")

    def fake_ocr(input_file, output_file, **kwargs):
        assert input_file.read() == b"scan-pdf"
        assert kwargs["skip_text"] is True
        output_file.write(b"ocr-result")

    ocr_module.ocr = fake_ocr
    monkeypatch.setitem(sys.modules, "ocrmypdf", ocr_module)

    result = extract_document(source)

    assert result.pages[0].text == "erkannter Text"
    assert "OCR-Ergebnis kann Erkennungsfehler enthalten" in result.text


def test_scanned_pdf_without_ocr_returns_message_and_unreadable_marker(
    tmp_path, monkeypatch
):
    source = tmp_path / "scan.pdf"
    source.write_bytes(b"scan-pdf")
    _install_fake_pypdf(monkeypatch, {b"scan-pdf": [""]})
    monkeypatch.setitem(sys.modules, "ocrmypdf", None)

    result = extract_document(source)

    assert "backend <ocrmypdf> nicht installiert" in result.text
    assert "[Unleserlich: kein Text aus Seite 1 extrahierbar]" in result.text
    assert "wahrscheinlich bildbasiert" in result.text
    assert result.error


def test_docx_extracts_headings_tables_footnotes_and_manual_pages(
    tmp_path, monkeypatch
):
    source = tmp_path / "sample.docx"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr(
            "word/footnotes.xml",
            (
                '<w:footnotes xmlns:w="http://schemas.openxmlformats.org/'
                'wordprocessingml/2006/main">'
                '<w:footnote w:id="1"><w:p><w:r><w:t>Belegtext</w:t></w:r>'
                "</w:p></w:footnote></w:footnotes>"
            ),
        )
    blocks = []
    paragraph, table = _install_fake_docx(monkeypatch, blocks)
    blocks.extend(
        [
            paragraph("Ein Titel", "Heading 1"),
            table([["Spalte A", "Spalte B"]]),
            paragraph("Seite eins", page_break=True),
            paragraph("Seite zwei"),
        ]
    )

    result = extract_document(source)

    assert [page.page_number for page in result.pages[:2]] == [1, 2]
    assert "# Ein Titel" in result.pages[0].text
    assert "[Tabelle 1]\nSpalte A | Spalte B" in result.pages[0].text
    assert "[Fußnote 1]: Belegtext" in result.pages[-1].text
    assert result.pages[-1].page_number is None


def test_docx_missing_optional_dependency_is_reported(tmp_path, monkeypatch):
    source = tmp_path / "sample.docx"
    source.write_bytes(b"docx")
    monkeypatch.setitem(sys.modules, "docx", None)

    assert extract_text(source) == "backend <python-docx> nicht installiert"


def test_image_ocr_is_lazy_and_marks_uncertain_results(tmp_path, monkeypatch):
    source = tmp_path / "scan.png"
    source.write_bytes(b"image")

    class FakeImage:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

    image_module = types.ModuleType("PIL")
    image_module.Image = types.SimpleNamespace(open=lambda _path: FakeImage())
    ocr_module = types.ModuleType("pytesseract")
    ocr_module.image_to_string = lambda _image: "Bildtext"
    monkeypatch.setitem(sys.modules, "PIL", image_module)
    monkeypatch.setitem(sys.modules, "pytesseract", ocr_module)

    result = extract_document(source)

    assert result.pages[0].text == "Bildtext"
    assert "OCR-Ergebnis kann Erkennungsfehler enthalten" in result.text
    assert not result.error


def test_chunking_respects_size_and_keeps_source_pages():
    pages = [
        DocumentPage(1, "alpha"),
        DocumentPage(2, "beta"),
    ]

    chunks = chunk_document(pages, max_chars=11)

    assert all(len(chunk.text) <= 11 for chunk in chunks)
    assert [chunk.page_numbers for chunk in chunks] == [(1, 2)]


def test_chunking_splits_long_paragraph_without_losing_page_reference():
    chunks = chunk_document([DocumentPage(7, "alpha beta gamma")], max_chars=6)

    assert all(len(chunk.text) <= 6 for chunk in chunks)
    assert all(chunk.page_numbers == (7,) for chunk in chunks)
    assert "".join(chunk.text for chunk in chunks) == "alpha beta gamma"


def test_chunking_preserves_blank_line_section_boundaries():
    text = "Heading\n\nBody paragraph"

    chunks = chunk_document([DocumentPage(4, text)], max_chars=9)

    assert "".join(chunk.text for chunk in chunks) == text
    assert all(len(chunk.text) <= 9 for chunk in chunks)


def test_chunking_rejects_non_positive_size():
    with pytest.raises(ValueError, match="mindestens 1"):
        chunk_document([DocumentPage(1, "text")], max_chars=0)


def test_optional_backends_are_listed_without_active_installer_commands():
    repository = Path(__file__).parents[1]
    requirements = (repository / "requirements-optional.txt").read_text(
        encoding="utf-8"
    )
    installer = (repository / "scripts/install.sh").read_text(encoding="utf-8")
    optional_section = installer.split(
        "# Optionale Tools (manuell, auf dem Server):", maxsplit=1
    )[1]

    assert "pypdf" in requirements
    assert "python-docx" in requirements
    assert "pytesseract" in requirements
    assert "ocrmypdf" in requirements
    assert "Pillow" in requirements
    assert "libretranslate-client" in requirements
    assert all(
        not line.strip() or line.lstrip().startswith("#")
        for line in optional_section.splitlines()
    )
