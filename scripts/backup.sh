#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
FORCE=false
DESTINATION=""

usage() {
  echo "Usage: $0 [destination-directory] [--force]" >&2
}

for argument in "$@"; do
  case "$argument" in
    --force) FORCE=true ;;
    *)
      if [[ -n "$DESTINATION" ]]; then
        usage
        exit 2
      fi
      DESTINATION="$argument"
      ;;
  esac
done

if [[ -z "$DESTINATION" ]]; then
  DESTINATION="$ROOT_DIR/backups/$(date +%Y%m%d-%H%M%S)"
fi

if [[ -L "$DESTINATION" ]]; then
  echo "FEHLER: Symlink als Backup-Ziel wird nicht unterstützt." >&2
  exit 1
fi
ROOT_DIR="$(realpath -e -- "$ROOT_DIR")"
DESTINATION="$(realpath -m -- "$DESTINATION")"
if [[ "$DESTINATION" == "/" || "$DESTINATION" == "$ROOT_DIR" ]]; then
  echo "FEHLER: Ungültiger Backup-Zielpfad." >&2
  exit 1
fi
case "$ROOT_DIR/" in
  "$DESTINATION/"*)
    echo "FEHLER: Backup-Ziel darf kein übergeordnetes Verzeichnis des Projekts sein." >&2
    exit 1
    ;;
esac
case "$DESTINATION/" in
  "$ROOT_DIR/"*)
    case "$DESTINATION/" in
      "$ROOT_DIR/backups/"*) ;;
      *)
        echo "FEHLER: Backup-Ziele innerhalb des Projekts müssen unter backups/ liegen." >&2
        exit 1
        ;;
    esac
    ;;
esac
if [[ -e "$DESTINATION" ]]; then
  if [[ "$FORCE" != true ]]; then
    echo "FEHLER: Ziel existiert bereits; mit --force darf es ersetzt werden." >&2
    exit 1
  fi
  if [[ ! -d "$DESTINATION" ]]; then
    echo "FEHLER: Vorhandenes Ziel ist kein Verzeichnis." >&2
    exit 1
  fi
  rm -rf -- "$DESTINATION"
fi

mkdir -p -- "$DESTINATION"
cp -a -- "$ROOT_DIR/workflows" "$DESTINATION/workflows"
if [[ -d "$ROOT_DIR/memory" ]]; then
  cp -a -- "$ROOT_DIR/memory" "$DESTINATION/memory"
else
  mkdir -- "$DESTINATION/memory"
fi
echo "OK: Backup erstellt unter $DESTINATION"
