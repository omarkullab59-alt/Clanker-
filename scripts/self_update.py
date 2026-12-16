"""Kontrollierter, gegateter Update-Anwender für Clanker (Phase 7).

Grundsatz: Dieses Skript wendet ein Update NUR an, wenn alle Freigabe-Gates
erfüllt sind (geprüft über ``update_guard.evaluate_payload``): Branch ``main``,
CI bestanden, Backup vorhanden, Freigabe ``approved`` und nur sichere Aktionen.
Es öffnet niemals Ports, gibt kein Geld aus und löscht nichts außerhalb des
Projektordners. Ablauf: Backup → Fast-Forward auf ``main`` → Preflight →
Cockpit-Neustart → Health-Check. Scheitert ein Schritt oder der Health-Check,
wird automatisch auf den vorherigen Commit zurückgerollt.

Alles ist injizierbar (``runner``/``health_check``), damit Tests ohne echte
git-/systemctl-Aufrufe laufen. Ohne ``--apply`` wird nichts ausgeführt – es wird
nur die Gate-Bewertung ausgegeben.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.update_guard import evaluate_payload

Runner = Callable[[Sequence[str]], str]
HealthCheck = Callable[[], bool]

# Reihenfolge der Update-Schritte (nur sichere, lokale Aktionen).
_UPDATE_STEPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("backup", ("bash", "scripts/backup.sh")),
    ("fetch", ("git", "fetch", "--depth=50", "origin", "main")),
    ("fast_forward", ("git", "merge", "--ff-only", "origin/main")),
    ("preflight", ("bash", "scripts/bootstrap.sh", "--check")),
    ("restart", ("systemctl", "--user", "restart", "clanker-cockpit")),
)


class SelfUpdateError(RuntimeError):
    """Ein Update-Schritt oder der Health-Check ist fehlgeschlagen."""


def shell_runner(command: Sequence[str]) -> str:
    """Standard-Runner: führt ein Kommando im Projektordner aus (nonzero -> Fehler)."""
    result = subprocess.run(
        list(command),
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=600,
        check=True,
    )
    return result.stdout


def http_health_check(url: str = "http://127.0.0.1:18790/api/status", timeout: float = 10.0) -> bool:
    """True, wenn das Cockpit nach dem Update wieder gesund antwortet."""
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            if response.status != 200:
                return False
            data = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError):
        return False
    return data.get("status") == "ok"


def apply_update(
    *,
    gate: Mapping[str, object],
    runner: Runner,
    health_check: HealthCheck,
) -> dict[str, object]:
    """Wendet das Update an – nur wenn ``gate`` freigegeben ist. Rollback bei Fehler."""
    if gate.get("status") != "ready" or gate.get("deploy_allowed") is not True:
        return {
            "status": "blocked",
            "executed": False,
            "message": "Freigabe-Gates nicht erfüllt – kein Update ausgeführt.",
            "gate": dict(gate),
        }

    before = runner(["git", "rev-parse", "HEAD"]).strip()
    done: list[str] = []
    try:
        for name, command in _UPDATE_STEPS:
            runner(list(command))
            done.append(name)
        if not health_check():
            raise SelfUpdateError("Health-Check nach dem Update fehlgeschlagen.")
    except (SelfUpdateError, subprocess.SubprocessError, OSError) as error:
        rollback: list[str] = []
        try:
            runner(["git", "reset", "--hard", before])
            rollback.append("git_reset")
            runner(["systemctl", "--user", "restart", "clanker-cockpit"])
            rollback.append("restart")
        except (subprocess.SubprocessError, OSError) as rollback_error:  # pragma: no cover
            return {
                "status": "rollback_failed",
                "executed": True,
                "before": before,
                "completed_steps": done,
                "rollback": rollback,
                "message": f"{error} / Rollback-Fehler: {rollback_error}",
            }
        return {
            "status": "rolled_back",
            "executed": True,
            "before": before,
            "completed_steps": done,
            "rollback": rollback,
            "message": str(error),
        }

    after = runner(["git", "rev-parse", "HEAD"]).strip()
    return {
        "status": "applied",
        "executed": True,
        "before": before,
        "after": after,
        "completed_steps": done,
        "message": "Update angewendet und Health-Check bestanden.",
    }


def run_from_payload(
    payload: Mapping[str, object],
    *,
    apply: bool = False,
    runner: Runner | None = None,
    health_check: HealthCheck | None = None,
) -> dict[str, object]:
    """Bewertet die Gates und wendet – nur mit ``apply=True`` – das Update an."""
    gate = evaluate_payload(payload)
    if not apply:
        return gate
    return apply_update(
        gate=gate,
        runner=runner or shell_runner,
        health_check=health_check or http_health_check,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Kontrollierter Update-Anwender (Gates via update_guard)."
    )
    parser.add_argument("--stdin-json", action="store_true", help="Gate-Payload als JSON über stdin.")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Update wirklich anwenden (sonst nur Gate-Bewertung ausgeben).",
    )
    args = parser.parse_args()

    if not args.stdin_json:
        print(json.dumps({"status": "blocked", "executed": False,
                          "message": "JSON-Eingabe mit --stdin-json bereitstellen."}, ensure_ascii=False))
        return 2
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError as error:
        print(json.dumps({"status": "blocked", "executed": False, "message": str(error)}, ensure_ascii=False))
        return 2
    if not isinstance(payload, dict):
        print(json.dumps({"status": "blocked", "executed": False, "message": "JSON-Objekt erwartet."}, ensure_ascii=False))
        return 2

    result = run_from_payload(payload, apply=args.apply)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
