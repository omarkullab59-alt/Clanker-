"""Pull-/Paket-Skript für die ENGEN Maschinenraum-Modelle (keine LLMs).

Auf einem Rechner MIT Internet ausführen (z. B. deinem PC). Lädt die im Katalog
(`config/machine_room.yaml`) als ``kind: narrow`` markierten Standard-Modelle in
einen Ordner, der dann auf die VM hochgeladen wird. Dieses Skript lädt nichts in
Claudes Sandbox – dort ist kein Netz; es ist für deine Maschine gedacht.

Beispiele:
    python3 scripts/pull_machine_room.py --list
    python3 scripts/pull_machine_room.py --download ./machine_room_models
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import machine_room as mr


def narrow_models(manifest: dict | None = None) -> list[dict]:
    """Die Standard-Modelle aller engen Sektionen (mit/ohne HF-Repo)."""
    data = manifest or mr.load_manifest()
    out: list[dict] = []
    for section in mr.sections_of_kind("narrow", data):
        default = mr.default_for(section, data) or {}
        out.append(
            {
                "section": section,
                "task": data["sections"][section].get("task", ""),
                "name": default.get("name"),
                "license": default.get("license"),
                "hf_repo": default.get("hf_repo"),
                "source": default.get("source"),
            }
        )
    return out


def format_list(models: list[dict]) -> str:
    lines = ["Enge Maschinenraum-Modelle (keine LLMs):", ""]
    for m in models:
        auto = f"HF: {m['hf_repo']}" if m.get("hf_repo") else "manueller Download"
        lines.append(f"- [{m['section']}] {m['name']}  ({m['license']})  → {auto}")
        lines.append(f"    Aufgabe: {m['task']}")
    manual = [m for m in models if not m.get("hf_repo")]
    if manual:
        lines.append("")
        lines.append("Hinweis: " + ", ".join(m["name"] for m in manual) + " haben eigene Downloader.")
    return "\n".join(lines)


def download(target_dir: Path, models: list[dict]) -> int:
    """Lädt die HF-Modelle nach target_dir und schreibt ein manifest.json."""
    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        print(
            "huggingface_hub fehlt. Installiere es auf deinem Rechner:\n"
            "    pip install huggingface_hub\n"
            "und führe das Skript erneut aus.",
            file=sys.stderr,
        )
        return 2

    target_dir.mkdir(parents=True, exist_ok=True)
    pulled: list[dict] = []
    for model in models:
        repo = model.get("hf_repo")
        if not repo:
            print(f"übersprungen (manueller Download): {model['name']}")
            continue
        dest = target_dir / model["section"]
        print(f"lade {repo} → {dest} …")
        try:
            snapshot_download(repo_id=repo, local_dir=str(dest))
            pulled.append({**model, "path": str(dest)})
        except Exception as error:  # noqa: BLE001 - Netz/Repo-Fehler melden, weitermachen
            print(f"  Fehler bei {repo}: {error}", file=sys.stderr)

    manifest_path = target_dir / "manifest.json"
    manifest_path.write_text(json.dumps(pulled, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nFertig. {len(pulled)} Modelle, Manifest: {manifest_path}")
    print("Diesen Ordner auf die VM hochladen und OLLAMA_BASE_URL/Adapter darauf zeigen lassen.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Enge Maschinenraum-Modelle auflisten/laden.")
    parser.add_argument("--list", action="store_true", help="nur anzeigen, was geladen würde")
    parser.add_argument("--download", metavar="DIR", help="Modelle in DIR laden (braucht Internet)")
    args = parser.parse_args(argv)

    try:
        models = narrow_models()
    except mr.MachineRoomError as error:
        print(json.dumps({"status": "invalid", "message": str(error)}, ensure_ascii=False))
        return 2

    if args.download:
        return download(Path(args.download), models)
    # Default/--list: nur anzeigen.
    print(format_list(models))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
