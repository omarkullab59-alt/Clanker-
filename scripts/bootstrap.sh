#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
CHECK_ONLY=false

if (($# > 1)); then
  echo "Usage: $0 [--check]" >&2
  exit 2
fi
if (($# == 1)); then
  if [[ "$1" != "--check" ]]; then
    echo "Usage: $0 [--check]" >&2
    exit 2
  fi
  CHECK_ONLY=true
fi

cd "$ROOT_DIR"
missing_tools=()
for tool in python3 ruby docker curl; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    missing_tools+=("$tool")
  fi
done
if command -v docker >/dev/null 2>&1 && ! docker compose version >/dev/null 2>&1; then
  missing_tools+=("docker compose")
fi

if ((${#missing_tools[@]})); then
  if [[ "$CHECK_ONLY" == true ]]; then
    printf 'FEHLER: fehlende Werkzeuge: %s; --check installiert nichts.\n' \
      "${missing_tools[*]}" >&2
    exit 1
  fi
  echo "INFO: Installiere fehlende Werkzeuge mit scripts/install.sh."
  if ! bash scripts/install.sh; then
    echo "FEHLER: Werkzeug-Installation fehlgeschlagen." >&2
    exit 1
  fi
fi

if ! docker info >/dev/null 2>&1; then
  echo "FEHLER: Docker-Daemon ist nicht erreichbar; bitte manuell starten." >&2
  exit 1
fi

if ! running_services="$(docker compose ps --services --status running 2>/dev/null)"; then
  echo "FEHLER: Docker-Compose-Status konnte nicht gelesen werden." >&2
  exit 1
fi
skip_ports=()
if printf '%s\n' "$running_services" | grep -Fxq "litellm"; then
  skip_ports+=("4000")
fi
if printf '%s\n' "$running_services" | grep -Fxq "n8n"; then
  skip_ports+=("5678")
fi
skip_ports_value="$(IFS=,; echo "${skip_ports[*]}")"

if ! PREFLIGHT_SKIP_PORTS="$skip_ports_value" bash scripts/preflight.sh; then
  echo "FEHLER: Preflight fehlgeschlagen; Dienste wurden nicht gestartet." >&2
  exit 1
fi

if [[ "$CHECK_ONLY" == true ]]; then
  echo "OK: Voraussetzungen geprüft; --check hat nichts installiert oder gestartet."
  exit 0
fi

if ! docker compose up -d; then
  echo "FEHLER: docker compose up -d fehlgeschlagen." >&2
  exit 1
fi

wait_for_http() {
  local label="$1"
  local url="$2"
  local mode="$3"
  local status=""
  local attempt
  for ((attempt = 1; attempt <= 60; attempt++)); do
    status="$(curl --silent --output /dev/null --write-out '%{http_code}' \
      --max-time 2 "$url" 2>/dev/null || true)"
    if [[ "$mode" == "litellm" && "$status" =~ ^(200|401|403)$ ]] ||
      [[ "$mode" == "port" && "$status" =~ ^[1-5][0-9][0-9]$ ]]; then
      echo "OK: $label erreichbar (HTTP $status)."
      return 0
    fi
    sleep 1
  done
  echo "FEHLER: $label nach 60 Sekunden nicht erreichbar (HTTP ${status:-000})." >&2
  return 1
}

if ! wait_for_http "LiteLLM /v1/models" "http://127.0.0.1:4000/v1/models" "litellm"; then
  exit 1
fi
if ! wait_for_http "n8n-Port 5678" "http://127.0.0.1:5678/" "port"; then
  exit 1
fi

echo "OK: Clanker ist bereit. Naechste Schritte: Web-Chat separat starten; Workflows bei Bedarf manuell importieren."
