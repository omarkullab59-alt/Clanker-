"""Offline-Blueprint der lokalen Sprach-Pipeline fuer Phase 6b."""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable

PIPELINE_STAGES = (
    "wake_word",
    "whisper_stt",
    "litellm_llm",
    "piper_tts",
)


def voice_pipeline_plan(
    providers: Iterable[str] = (),
    host_only: bool = True,
) -> dict[str, object]:
    """Beschreibt einen Trockenlauf ohne Audio-, Mikrofon- oder Netzzugriff."""
    extra_providers = [
        provider.strip()
        for provider in providers
        if isinstance(provider, str) and provider.strip()
    ]
    return {
        "status": "dry_run",
        "host_only": host_only,
        "stages": list(PIPELINE_STAGES),
        "wake_word": "openWakeWord",
        "stt": "Whisper",
        "llm": "LiteLLM",
        "tts": "Piper",
        "alternative_tts": "sherpa-onnx",
        "extra_providers": extra_providers,
        "network_actions": 0,
        "audio_actions": 0,
        "confirmation_required": True,
        "gateway": "127.0.0.1:18789",
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Erzeugt einen lokalen Sprach-Pipeline-Trockenlauf."
    )
    parser.add_argument("--provider", action="append", default=[])
    args = parser.parse_args()
    print(
        json.dumps(
            voice_pipeline_plan(providers=args.provider),
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
