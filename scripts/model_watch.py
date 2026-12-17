"""Offline-Blueprint fuer kontrollierte LiteLLM-Modellvorschlaege."""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable
from pathlib import Path

FREE_MARKERS = ("-free", ":free")


def build_proposal(
    current_models: Iterable[str],
    discovered_models: Iterable[str],
) -> dict[str, object]:
    """Vergleicht nur bekannte Modellnamen; fuehrt keine Provider-Abfrage aus."""
    current = {
        model.strip()
        for model in current_models
        if isinstance(model, str) and model.strip()
    }
    candidates = [
        model.strip()
        for model in discovered_models
        if isinstance(model, str)
        and model.strip()
        and any(marker in model.lower() for marker in FREE_MARKERS)
        and model.strip() not in current
    ]
    return {
        "status": "proposal",
        "network_actions": 0,
        "config_path": "config/litellm.config.yaml",
        "current_count": len(current),
        "candidate_count": len(candidates),
        "candidates": sorted(set(candidates)),
        "change_applied": False,
        "approval_required": True,
    }


def read_json_models(path: Path) -> list[str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise TypeError("Fixture muss eine JSON-Liste sein.")
    return [item for item in payload if isinstance(item, str)]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Erzeugt einen Offline-Modellvorschlag ohne Netz oder Config-Aenderung."
    )
    parser.add_argument(
        "--discovered",
        type=Path,
        help="Lokale JSON-Liste mit Modellnamen; keine Provider-Abfrage.",
    )
    args = parser.parse_args()

    discovered = (
        read_json_models(args.discovered)
        if args.discovered is not None
        else []
    )
    try:
        proposal = build_proposal(
            current_models=(
                "gemini-free",
                "groq-free",
                "openrouter-free",
                "nvidia-free",
                "local-small",
            ),
            discovered_models=discovered,
        )
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(json.dumps({"status": "invalid", "message": str(error)}, ensure_ascii=False))
        return 2

    print(json.dumps(proposal, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
