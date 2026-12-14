"""Offline-Schnittstelle zum Extrahieren von Text aus Dokumenten."""

import argparse
import json
import sys
from pathlib import Path

TEXT_SUFFIXES = {".md", ".txt"}
IMAGE_SUFFIXES = {".bmp", ".jpeg", ".jpg", ".png", ".tif", ".tiff"}


def extract_text(path: str | Path, backend: str = "stub") -> str:
    """Liest Markdown/Textdateien oder meldet das fehlende Format-Backend."""
    source = Path(path)
    if backend != "stub":
        return f"backend <{backend}> nicht installiert"
    if source.suffix.casefold() not in TEXT_SUFFIXES:
        missing_backend = (
            "tesseract"
            if source.suffix.casefold() in IMAGE_SUFFIXES
            else "docling"
        )
        return f"backend <{missing_backend}> nicht installiert"
    if not source.is_file():
        return f"datei nicht gefunden: {source}"
    if source.suffix.casefold() in TEXT_SUFFIXES:
        return source.read_text(encoding="utf-8")
    return f"datei nicht gefunden: {source}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Extrahiert Markdown/Text offline.")
    parser.add_argument("path")
    parser.add_argument("--backend", default="stub")
    args = parser.parse_args()
    print(json.dumps({"text": extract_text(args.path, args.backend)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
