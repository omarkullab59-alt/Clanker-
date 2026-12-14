#!/usr/bin/env python3
"""Erzeugt eine OpenClaw-Konfiguration für den lokalen LiteLLM-Proxy."""

import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_ENV_FILE = ROOT_DIR / ".env"


def read_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        name, separator, value = line.partition("=")
        if not separator or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name.strip()):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[name.strip()] = value
    return values


def build_config(environment: dict[str, str], env_file: Path) -> dict:
    file_values = read_env_file(env_file)
    master_key = environment.get("LITELLM_MASTER_KEY") or file_values.get(
        "LITELLM_MASTER_KEY"
    )
    if not master_key:
        raise ValueError("LITELLM_MASTER_KEY fehlt oder ist leer.")

    api_base = (
        environment.get("LITELLM_API_BASE")
        or file_values.get("LITELLM_API_BASE")
        or "http://localhost:4000/v1"
    )
    model = (
        environment.get("LITELLM_MODEL")
        or file_values.get("LITELLM_MODEL")
        or "gemini-free"
    )
    skills_dir = (
        environment.get("SKILLS_DIR")
        or file_values.get("SKILLS_DIR")
        or "./skills"
    )

    return {
        "gateway": {"mode": "local", "bind": "loopback", "port": 18789},
        "models": {
            "providers": {
                "litellm": {
                    "baseUrl": api_base,
                    "api": "openai-completions",
                    "apiKey": {
                        "source": "env",
                        "provider": "default",
                        "id": "LITELLM_MASTER_KEY",
                    },
                    "models": [
                        {
                            "id": model,
                            "name": f"{model} via LiteLLM",
                            "contextWindow": 128000,
                            "maxTokens": 32768,
                            "input": ["text"],
                        }
                    ],
                }
            }
        },
        "agents": {"defaults": {"model": {"primary": f"litellm/{model}"}}},
        "skills": {"load": {"extraDirs": [skills_dir]}},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        help="Zieldatei; ohne Angabe wird JSON nach stdout geschrieben.",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=DEFAULT_ENV_FILE,
        help="Lokale dotenv-Datei (Standard: Repo-.env).",
    )
    parser.add_argument("--force", action="store_true", help="Bestehende Datei ersetzen.")
    args = parser.parse_args()

    try:
        config = build_config(dict(os.environ), args.env_file)
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1

    rendered = json.dumps(config, ensure_ascii=False, indent=2) + "\n"
    if args.output is None:
        sys.stdout.write(rendered)
        return 0

    if args.output.exists() and not args.force:
        print(f"Zieldatei existiert bereits: {args.output} (verwende --force)", file=sys.stderr)
        return 1
    try:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    except OSError as error:
        print(f"Konfiguration konnte nicht geschrieben werden: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
