"""Offline-Schnittstelle zum Extrahieren und Chunking von Dokumenten."""

import argparse
import io
import json
import re
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

TEXT_SUFFIXES = {".md", ".txt"}
IMAGE_SUFFIXES = {".bmp", ".jpeg", ".jpg", ".png", ".tif", ".tiff"}
PDF_LAYOUT_WARNING = (
    "PDF-Struktur (Überschriften, Tabellen und Fußnoten) ist nur best-effort "
    "erkennbar; Textreihenfolge und Layout können abweichen."
)
OCR_QUALITY_WARNING = "OCR-Ergebnis kann Erkennungsfehler enthalten; bitte Quelle prüfen."


@dataclass(frozen=True)
class DocumentPage:
    """Extrahierter Seiteninhalt; page_number ist nur bei bekannter Seite gesetzt."""

    page_number: int | None
    text: str


@dataclass(frozen=True)
class DocumentContent:
    """Dokumentinhalt mit Seitenbezug und expliziten Extraktionshinweisen."""

    pages: tuple[DocumentPage, ...]
    warnings: tuple[str, ...] = ()
    error: bool = False

    @property
    def text(self) -> str:
        if not self.pages:
            return "\n".join(self.warnings)
        parts = []
        for page in self.pages:
            prefix = (
                f"[Seite {page.page_number}]\n"
                if page.page_number is not None
                else ""
            )
            parts.append(prefix + page.text)
        parts.extend(f"[Hinweis: {warning}]" for warning in self.warnings)
        return "\n\n".join(parts)


@dataclass(frozen=True)
class DocumentChunk:
    """Ein Textabschnitt mit den bekannten Quellseiten."""

    text: str
    page_numbers: tuple[int, ...]


def _failure(message: str) -> DocumentContent:
    return DocumentContent((), (message,), True)


def _read_pdf(source: Path) -> DocumentContent:
    try:
        from pypdf import PdfReader
    except ImportError:
        return _failure("backend <pypdf> nicht installiert")

    try:
        reader = PdfReader(str(source))
        page_texts = [(page.extract_text() or "") for page in reader.pages]
    except Exception as exc:  # noqa: BLE001 - pypdf raises several parser errors
        return _failure(f"PDF konnte nicht gelesen werden: {exc}")

    warnings = [PDF_LAYOUT_WARNING]
    pages_without_text = [
        number
        for number, page_text in enumerate(page_texts, start=1)
        if not page_text.strip()
    ]
    needs_ocr = bool(pages_without_text)
    readable_pages = [bool(page_text.strip()) for page_text in page_texts]
    if needs_ocr:
        page_list = ", ".join(str(number) for number in pages_without_text)
        warnings.append(
            f"PDF-Seiten {page_list} wahrscheinlich bildbasiert "
            "(keine extrahierbare Textebene); OCR-Fallback wird versucht."
        )
        ocr_pages, ocr_warning = _ocr_pdf(source)
        if ocr_warning:
            warnings.append(ocr_warning)
        elif ocr_pages is not None:
            warnings.append(OCR_QUALITY_WARNING)
            for index, text in enumerate(ocr_pages[: len(page_texts)]):
                if not page_texts[index].strip():
                    page_texts[index] = text
                    readable_pages[index] = bool(text.strip())

    pages = []
    for number, text in enumerate(page_texts, start=1):
        page_text = text.strip()
        if not page_text:
            page_text = f"[Unleserlich: kein Text aus Seite {number} extrahierbar]"
            warnings.append(f"Kein lesbarer Text aus PDF-Seite {number} extrahiert.")
        pages.append(DocumentPage(number, page_text))
    return DocumentContent(
        tuple(pages),
        tuple(dict.fromkeys(warnings)),
        error=not any(readable_pages),
    )


def _ocr_pdf(source: Path) -> tuple[list[str] | None, str | None]:
    try:
        import ocrmypdf
    except ImportError:
        return None, (
            "OCR-Fallback nicht verfügbar: backend <ocrmypdf> nicht installiert."
        )

    try:
        output = io.BytesIO()
        ocrmypdf.ocr(
            io.BytesIO(source.read_bytes()),
            output,
            skip_text=True,
            progress_bar=False,
        )
        output.seek(0)
        from pypdf import PdfReader

        reader = PdfReader(output)
        return [(page.extract_text() or "") for page in reader.pages], None
    except Exception as exc:  # noqa: BLE001 - optional OCR engines have varied errors
        return None, f"OCR-Fallback fehlgeschlagen: {exc}"


def _read_docx(source: Path) -> DocumentContent:
    try:
        from docx import Document
        from docx.oxml.table import CT_Tbl
        from docx.oxml.text.paragraph import CT_P
        from docx.table import Table
        from docx.text.paragraph import Paragraph
    except ImportError:
        return _failure("backend <python-docx> nicht installiert")

    try:
        document = Document(str(source))
        blocks = []
        page_breaks = []
        table_number = 0
        for element in document.element.body.iterchildren():
            if isinstance(element, CT_P):
                paragraph = Paragraph(element, document)
                text = paragraph.text
                style_name = getattr(
                    getattr(paragraph, "style", None), "name", ""
                )
                heading = re.match(r"^(?:Heading|Überschrift)\s+([1-9])$", style_name)
                if heading and text.strip():
                    text = f'{"#" * int(heading.group(1))} {text}'
                blocks.append(text)
                page_breaks.append(
                    bool(
                        element.xpath(
                            ".//w:br[@w:type='page'] | .//w:lastRenderedPageBreak"
                        )
                    )
                )
            elif isinstance(element, CT_Tbl):
                table_number += 1
                table = Table(element, document)
                rows = [
                    " | ".join(cell.text for cell in row.cells)
                    for row in table.rows
                ]
                blocks.append(f"[Tabelle {table_number}]\n" + "\n".join(rows))
                page_breaks.append(False)
    except Exception as exc:  # noqa: BLE001 - python-docx/XML raises varied errors
        return _failure(f"DOCX konnte nicht gelesen werden: {exc}")

    footnotes, footnote_warning = _read_docx_footnotes(source)
    footnote_block = "Fußnoten:\n" + "\n".join(footnotes) if footnotes else ""

    warnings = []
    if footnote_warning:
        warnings.append(footnote_warning)

    if any(page_breaks):
        page_blocks: list[list[str]] = [[]]
        for text, page_break in zip(blocks, page_breaks):
            if text:
                page_blocks[-1].append(text)
            if page_break:
                page_blocks.append([])
        pages = tuple(
            DocumentPage(number, "\n\n".join(page))
            for number, page in enumerate(page_blocks, start=1)
        )
        if footnote_block:
            pages += (DocumentPage(None, footnote_block),)
        return DocumentContent(
            pages,
            tuple(warnings),
            error=not any(page.text.strip() for page in pages),
        )

    if footnote_block:
        blocks.append(footnote_block)
    page_text = "\n\n".join(block for block in blocks if block)
    return DocumentContent(
        (DocumentPage(None, page_text),),
        tuple(warnings),
        error=not bool(page_text.strip()),
    )


def _read_docx_footnotes(source: Path) -> tuple[list[str], str | None]:
    try:
        with zipfile.ZipFile(source) as archive:
            if "word/footnotes.xml" not in archive.namelist():
                return [], None
            root = ElementTree.fromstring(archive.read("word/footnotes.xml"))
    except (ElementTree.ParseError, OSError, zipfile.BadZipFile):
        return [], "DOCX-Fußnoten konnten nicht zuverlässig gelesen werden."

    namespace = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    footnotes = []
    for note in root.iter(f"{namespace}footnote"):
        note_id = note.get(f"{namespace}id")
        if note_id in {"-1", "0"}:
            continue
        text = "".join(
            element.text or ""
            for element in note.iter(f"{namespace}t")
        ).strip()
        if text:
            footnotes.append(f"[Fußnote {note_id}]: {text}")
    return footnotes, None


def _read_image(source: Path) -> DocumentContent:
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        return _failure(
            "OCR für Bilder nicht verfügbar: backend <pytesseract> oder <Pillow> "
            "nicht installiert."
        )
    try:
        with Image.open(source) as image:
            text = pytesseract.image_to_string(image)
    except Exception as exc:  # noqa: BLE001 - image/OCR backends raise varied errors
        return _failure(f"backend <pytesseract> OCR fehlgeschlagen: {exc}")

    if not text.strip():
        return DocumentContent(
            (DocumentPage(None, "[Unleserlich: kein Text im Bild erkannt]"),),
            ("OCR lieferte keinen lesbaren Text.",),
            True,
        )
    return DocumentContent(
        (DocumentPage(None, text.strip()),),
        (OCR_QUALITY_WARNING,),
    )


def extract_document(path: str | Path, backend: str = "stub") -> DocumentContent:
    """Liest unterstützte Formate und gibt Seiten sowie Unsicherheitshinweise zurück."""
    source = Path(path)
    if backend != "stub":
        return _failure(f"backend <{backend}> nicht installiert")
    if not source.is_file():
        return _failure(f"datei nicht gefunden: {source}")

    suffix = source.suffix.casefold()
    if suffix == ".pdf":
        return _read_pdf(source)
    if suffix == ".docx":
        return _read_docx(source)
    if suffix in IMAGE_SUFFIXES:
        return _read_image(source)
    if suffix in TEXT_SUFFIXES:
        try:
            text = source.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return _failure(
                "Textdatei ist nicht gültiges UTF-8; Inhalt wurde nicht rekonstruiert."
            )
        return DocumentContent((DocumentPage(None, text),))
    return _failure("backend <docling> nicht installiert")


def extract_text(path: str | Path, backend: str = "stub") -> str:
    """Kompatible Textschnittstelle; optionale Bibliotheken werden nur bei Bedarf geladen."""
    return extract_document(path, backend).text


def _split_long_text(text: str, max_chars: int) -> list[str]:
    parts = []
    while len(text) > max_chars:
        split_at = text.rfind("\n\n", 0, max_chars + 1)
        if split_at >= 0 and split_at + 2 <= max_chars:
            split_at += 2
        else:
            split_at = max(
                text.rfind(" ", 0, max_chars),
                text.rfind("\n", 0, max_chars),
                text.rfind("\t", 0, max_chars),
            )
            if split_at > 0:
                split_at += 1
        if split_at <= 0:
            split_at = max_chars
        parts.append(text[:split_at])
        text = text[split_at:]
    if text:
        parts.append(text)
    return parts


def chunk_document(
    document: DocumentContent | Sequence[DocumentPage],
    max_chars: int = 4000,
) -> list[DocumentChunk]:
    """Teilt Text abschnittsweise und erhält bekannte Seitenbezüge."""
    if max_chars < 1:
        raise ValueError("max_chars muss mindestens 1 sein.")

    pages = document.pages if isinstance(document, DocumentContent) else document
    chunks: list[DocumentChunk] = []
    current_text = ""
    current_pages: list[int] = []
    current_has_unpaged_text = False

    def flush() -> None:
        if current_text:
            chunks.append(DocumentChunk(current_text, tuple(current_pages)))

    for page in pages:
        pieces = _split_long_text(page.text, max_chars)
        for index, piece in enumerate(pieces):
            page_is_unpaged = page.page_number is None
            if current_text and current_has_unpaged_text != page_is_unpaged:
                flush()
                current_text = ""
                current_pages = []
                current_has_unpaged_text = False
            separator = "\n\n" if current_text and index == 0 else ""
            candidate = current_text + separator + piece
            if current_text and len(candidate) > max_chars:
                flush()
                current_text = piece
                current_pages = (
                    [page.page_number]
                    if page.page_number is not None
                    else []
                )
                current_has_unpaged_text = page_is_unpaged
            else:
                current_text = candidate
                current_has_unpaged_text = current_has_unpaged_text or page_is_unpaged
            if (
                page.page_number is not None
                and page.page_number not in current_pages
            ):
                current_pages.append(page.page_number)
    flush()
    return chunks


def main() -> int:
    parser = argparse.ArgumentParser(description="Extrahiert Dokumenttext offline.")
    parser.add_argument("path")
    parser.add_argument("--backend", default="stub")
    args = parser.parse_args()
    print(
        json.dumps(
            {"text": extract_text(args.path, args.backend)},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
