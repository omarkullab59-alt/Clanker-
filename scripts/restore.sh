#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
FORCE=false
DRY_RUN=false
SOURCE=""

usage() {
  echo "Usage: $0 backup-directory [--dry-run] [--force]" >&2
}

while (($#)); do
  case "$1" in
    --force) FORCE=true ;;
    --dry-run) DRY_RUN=true ;;
    -*)
      usage
      exit 2
      ;;
    *)
      if [[ -n "$SOURCE" ]]; then
        usage
        exit 2
      fi
      SOURCE="$1"
      ;;
  esac
  shift
done

if [[ -z "$SOURCE" || ! -d "$SOURCE" ]]; then
  echo "FEHLER: Backup-Verzeichnis fehlt oder existiert nicht." >&2
  exit 1
fi
SOURCE="$(realpath -e -- "$SOURCE")"
ROOT_DIR="$(realpath -e -- "$ROOT_DIR")"
if [[ ! -d "$SOURCE/workflows" || ! -d "$SOURCE/memory" ]]; then
  echo "FEHLER: Backup muss workflows/ und memory/ enthalten." >&2
  exit 1
fi
case "$ROOT_DIR/" in
  "$SOURCE/"*)
    echo "FEHLER: Projektordner oder übergeordnete Verzeichnisse können nicht als Backup-Quelle dienen." >&2
    exit 1
    ;;
esac
case "$SOURCE/" in
  "$ROOT_DIR/workflows/"*|"$ROOT_DIR/memory/"*)
  echo "FEHLER: Projektordner oder aktive Daten können nicht als Backup-Quelle dienen." >&2
  exit 1
  ;;
esac

if [[ "$DRY_RUN" == true ]]; then
  echo "DRY-RUN: würde workflows/ und memory/ aus $SOURCE wiederherstellen."
  if [[ "$FORCE" != true ]]; then
    echo "DRY-RUN: vorhandene Ziele würden ohne --force nicht ersetzt."
  fi
  exit 0
fi

if [[ "$FORCE" != true ]]; then
  echo "FEHLER: Wiederherstellung verändert Daten; zuerst mit --dry-run prüfen, dann --force angeben." >&2
  exit 1
fi

rm -rf -- "$ROOT_DIR/workflows" "$ROOT_DIR/memory"
cp -a -- "$SOURCE/workflows" "$ROOT_DIR/workflows"
cp -a -- "$SOURCE/memory" "$ROOT_DIR/memory"
echo "OK: Workflows und Gedächtnis aus $SOURCE wiederhergestellt."
