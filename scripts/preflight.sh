#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
errors=()

if ! command -v python3 >/dev/null 2>&1; then
  errors+=("python3 fehlt")
else
  missing_variables=""
  if missing_variables="$(python3 scripts/preflight_checks.py env .env.example .env 2>/dev/null)"; then
    :
  else
    if [[ -n "$missing_variables" ]]; then
      errors+=("nicht gesetzte Variablen: $missing_variables")
    else
      errors+=(".env-Variablen konnten nicht geprüft werden")
    fi
  fi

  for port in 4000 5678; do
    if [[ ",${PREFLIGHT_SKIP_PORTS:-}," == *",$port,"* ]]; then
      continue
    fi
    if ! occupied_port="$(python3 scripts/preflight_checks.py port "$port" 2>/dev/null)"; then
      errors+=("Port $port ist belegt")
    fi
  done
fi

if ! command -v ruby >/dev/null 2>&1; then
  errors+=("ruby fehlt (YAML-Prüfung)")
elif ! ruby -e 'require "yaml"; YAML.safe_load_file(ARGV.fetch(0), aliases: true)' \
  config/litellm.config.yaml >/dev/null 2>&1; then
  errors+=("config/litellm.config.yaml ist kein gültiges YAML")
fi

if ! command -v docker >/dev/null 2>&1; then
  errors+=("docker fehlt (Compose-Prüfung)")
elif ! docker compose config --quiet >/dev/null 2>&1; then
  errors+=("docker compose config ist fehlgeschlagen")
fi

if ((${#errors[@]} == 0)); then
  echo "OK"
  exit 0
fi

printf -v summary '%s; ' "${errors[@]}"
printf 'FEHLER: %s\n' "${summary%; }"
exit 1
