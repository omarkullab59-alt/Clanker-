"""Offline-Schnittstelle zum Extrahieren von Text aus Dokumenten."""

import argparse
import json
from pathlib import Path

TEXT_SUFFIXES = {".md", ".txt"}
IMAGE_SUFFIXES = {".bmp", ".jpeg", ".jpg", ".png", ".tif", ".tiff"}


def _extract_pdf(source: Path) -> str:
    """Extrahiert PDF-Text mit pypdf, falls installiert; sonst klare Meldung."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return "backend <pypdf> nicht installiert"
    try:
        reader = PdfReader(str(source))
        parts = [(page.extract_text() or "") for page in reader.pages]
    except Exception:  # noqa: BLE001 - pypdf wirft diverse Fehlertypen; bewusst degradieren
        return "pdf konnte nicht gelesen werden"
    return "\n".join(parts).strip()


def extract_text(path: str | Path, backend: str = "stub") -> str:
    """Liest Markdown/Text/PDF oder meldet das fehlende Format-Backend."""
    source = Path(path)
    if backend != "stub":
        return f"backend <{backend}> nicht installiert"
    suffix = source.suffix.casefold()
    if suffix == ".pdf":
        if not source.is_file():
            return f"datei nicht gefunden: {source}"
        return _extract_pdf(source)
    if suffix not in TEXT_SUFFIXES:
        missing_backend = "tesseract" if suffix in IMAGE_SUFFIXES else "docling"
        return f"backend <{missing_backend}> nicht installiert"
    if not source.is_file():
        return f"datei nicht gefunden: {source}"
    return source.read_text(encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Extrahiert Markdown/Text offline.")
    parser.add_argument("path")
    parser.add_argument("--backend", default="stub")
    args = parser.parse_args()
    print(json.dumps({"text": extract_text(args.path, args.backend)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
