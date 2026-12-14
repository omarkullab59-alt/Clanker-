"""Sicherer, offline-only Stub fuer die spaetere PC-Befehlsanbindung."""

import re
from collections.abc import Iterable


DANGEROUS_PATTERNS = (
    r"\brm\s+-[^\n]*r[^\n]*f\b",
    r"\bmkfs(?:\.\w+)?\b",
    r":\(\)\s*\{",
    r"\bdd\b[^\n]*\bif=",
    r"\bshutdown\b",
    r"\breboot\b",
)


def run_command(
    cmd: str,
    confirm: bool = False,
    allow: Iterable[str] | None = None,
) -> dict:
    """Fuehrt grundsaetzlich NICHTS aus; liefert nur Dry-Run oder Ablehnung."""
    if not isinstance(cmd, str) or not cmd.strip():
        return {
            "status": "invalid",
            "text": "Befehl darf nicht leer sein.",
            "command": cmd if isinstance(cmd, str) else "",
        }

    clean_cmd = cmd.strip()
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, clean_cmd, flags=re.IGNORECASE):
            return {
                "status": "blocked",
                "text": f"BLOCKED: Gefaehrliches Muster in <{clean_cmd}>",
                "command": clean_cmd,
            }

    if allow is not None:
        allowed_commands = [item.strip() for item in allow if isinstance(item, str)]
        permitted = any(
            clean_cmd == item
            or clean_cmd.startswith(item + " ")
            or clean_cmd.startswith(item + "\t")
            for item in allowed_commands
            if item
        )
        if not permitted:
            return {
                "status": "not_allowed",
                "text": f"Abgelehnt: <{clean_cmd}> ist nicht in der Erlaubnisliste.",
                "command": clean_cmd,
            }

    # TODO: Ein echtes Ausfuehren kommt erst mit einem expliziten Bestaetigungs-Gate
    # und in einer abgeschotteten Umgebung (VM/Container). Diese Funktion startet NIE.
    if confirm:
        return {
            "status": "confirmed_stub",
            "text": f"WÜRDE AUSFÜHREN: {clean_cmd}",
            "command": clean_cmd,
        }
    return {
        "status": "dry_run",
        "text": f"WÜRDE AUSFÜHREN: {clean_cmd}",
        "command": clean_cmd,
    }
