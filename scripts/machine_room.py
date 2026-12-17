"""Maschinenraum-Katalog: kleine lokale Spezialmodelle, deklarativ.

Liest ``config/machine_room.yaml`` – das Manifest, das sagt, welches kleine
Modell welche Aufgabe uebernimmt (Embedding, Reranker, Klassifikator, NER,
LLM-Arbeiter, Code-Arbeiter, STT, TTS). Reines Lesen; kein Netz, keine
Modell-Ausfuehrung. Die Gewichte werden separat gepullt/hochgeladen.

Zweck: eine einzige Quelle der Wahrheit, an der sich Adapter und Upload
ausrichten. ``default_for``/``options_for`` liefern die empfohlene bzw. alle
Kandidaten je Sektion.
"""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "config" / "machine_room.yaml"


class MachineRoomError(RuntimeError):
    """Fehler beim Lesen/Deuten des Maschinenraum-Manifests."""


def load_manifest(path: Path | str | None = None) -> dict:
    """Laedt das Manifest als Dict. Fehlt/ungueltig -> ``MachineRoomError``."""
    manifest_path = Path(path) if path is not None else DEFAULT_MANIFEST
    try:
        data = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    except OSError as error:
        raise MachineRoomError(f"Manifest nicht lesbar: {error}") from error
    except yaml.YAMLError as error:
        raise MachineRoomError(f"Manifest nicht gueltig: {error}") from error
    if not isinstance(data, dict) or "sections" not in data:
        raise MachineRoomError("Manifest braucht ein 'sections'-Objekt.")
    if not isinstance(data["sections"], dict):
        raise MachineRoomError("'sections' muss ein Objekt sein.")
    return data


def sections(manifest: dict | None = None) -> list[str]:
    """Namen aller Sektionen (Aufgabenbereiche) im Manifest."""
    data = manifest or load_manifest()
    return sorted(data["sections"])


def options_for(section: str, manifest: dict | None = None) -> list[dict]:
    """Alle Modell-Kandidaten einer Sektion."""
    data = manifest or load_manifest()
    if section not in data["sections"]:
        raise MachineRoomError(f"Unbekannte Sektion: {section}")
    opts = data["sections"][section].get("options") or []
    return [o for o in opts if isinstance(o, dict)]


def default_for(section: str, manifest: dict | None = None) -> dict | None:
    """Das empfohlene Erstwahl-Modell einer Sektion (als Options-Eintrag)."""
    data = manifest or load_manifest()
    if section not in data["sections"]:
        raise MachineRoomError(f"Unbekannte Sektion: {section}")
    name = data["sections"][section].get("default")
    for option in options_for(section, data):
        if option.get("name") == name:
            return option
    return None


def sections_of_kind(kind: str, manifest: dict | None = None) -> list[str]:
    """Sektionen eines Typs: ``narrow`` (enge Aufgaben-KI) oder ``llm``."""
    data = manifest or load_manifest()
    return sorted(s for s in data["sections"] if data["sections"][s].get("kind") == kind)


def summary(manifest: dict | None = None) -> dict:
    """Ueberblick: Sektion -> empfohlenes Modell + Lizenz + Kandidatenzahl."""
    data = manifest or load_manifest()
    out: dict[str, dict] = {}
    for section in sections(data):
        default = default_for(section, data)
        out[section] = {
            "task": data["sections"][section].get("task", ""),
            "default": (default or {}).get("name"),
            "license": (default or {}).get("license"),
            "candidates": len(options_for(section, data)),
        }
    return out
