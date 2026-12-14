"""Offline-Schnittstelle zum Extrahieren von Text aus Dokumenten."""

from pathlib import Path

TEXT_SUFFIXES = {".md", ".txt"}
IMAGE_SUFFIXES = {".bmp", ".jpeg", ".jpg", ".png", ".tif", ".tiff"}


def extract_text(path: str | Path, backend: str = "stub") -> str:
    """Liest Markdown/Textdateien oder meldet das fehlende Format-Backend."""
    source = Path(path)
    if backend != "stub":
        return f"backend <{backend}> nicht installiert"
    if source.suffix.casefold() in TEXT_SUFFIXES:
        return source.read_text(encoding="utf-8")

    # TODO: Docling für PDF->Markdown und Tesseract für OCR hier anbinden.
    missing_backend = "tesseract" if source.suffix.casefold() in IMAGE_SUFFIXES else "docling"
    return f"backend <{missing_backend}> nicht installiert"
