"""Test-/Optimierungs-Gruppe fuer MNS (das Pruef-Ministerium).

Prueft, ob das System funktioniert, bewertet die Ergebnisse und **schlaegt
Optimierungen vor**. Sie aendert das System NICHT selbst (keine unbeaufsichtigten
Umschreibungen, CLAUDE.md): Optimierung = Vorschlaege fuer die Leitung (den
Nutzer), die freigibt.

Die eigentliche Ausfuehrung der Checks ist ueber ``executor`` injizierbar
(``executor(name) -> (ok, detail)``), damit Tests nichts Echtes starten. Ein
Shell-Executor fuer den echten Betrieb liegt bei.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass

# Kritische Checks lassen das System als "broken" gelten, wenn sie scheitern.
CRITICAL = {"tests"}

# Name -> fester Shell-Befehl fuer den echten Betrieb (keine Nutzereingabe).
_SHELL_CHECKS: dict[str, list[str]] = {
    "tests": ["python3", "-m", "pytest", "-q"],
    "lint": ["ruff", "check", "."],
}


@dataclass
class CheckResult:
    name: str
    ok: bool
    critical: bool
    detail: str = ""

    def to_dict(self) -> dict:
        return {"name": self.name, "ok": self.ok, "critical": self.critical, "detail": self.detail}


def default_check_names() -> list[str]:
    return ["tests", "lint", "health"]


def shell_executor(name: str, timeout: float = 600.0) -> tuple[bool, str]:
    """Echter Executor: fuehrt den festen Befehl eines Checks aus (gated im Betrieb).

    ``health`` wird hier nicht per Netz geprueft (das macht das Cockpit selbst);
    ohne definierten Befehl gilt der Check als nicht ausgefuehrt.
    """
    cmd = _SHELL_CHECKS.get(name)
    if cmd is None:
        return False, f"kein Shell-Befehl fuer Check '{name}'"
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return False, repr(error)
    tail = (proc.stdout or proc.stderr or "").strip().splitlines()[-1:] or [""]
    return proc.returncode == 0, tail[0]


def run_checks(executor, names: list[str] | None = None) -> list[CheckResult]:
    """Fuehrt die Checks ueber den injizierbaren ``executor`` aus."""
    results: list[CheckResult] = []
    for name in names or default_check_names():
        try:
            ok, detail = executor(name)
        except Exception as error:  # noqa: BLE001 - ein Check-Fehler darf die Auswertung nicht reissen
            ok, detail = False, repr(error)
        results.append(CheckResult(name=name, ok=bool(ok), critical=name in CRITICAL, detail=str(detail)))
    return results


def evaluate(results: list[CheckResult]) -> str:
    """Gesamturteil: ``ok`` / ``degraded`` / ``broken`` / ``unknown``."""
    if not results:
        return "unknown"
    if any((not r.ok) and r.critical for r in results):
        return "broken"
    if any(not r.ok for r in results):
        return "degraded"
    return "ok"


def optimization_hints(results: list[CheckResult]) -> list[str]:
    """Vorschlaege (nie automatisch ausgefuehrt)."""
    hints: list[str] = []
    for result in results:
        if not result.ok:
            prefix = "KRITISCH" if result.critical else "Hinweis"
            hints.append(f"{prefix}: Check '{result.name}' beheben – {result.detail[:120]}")
    if not hints:
        hints.append("Alles gruen – keine Nachbesserung noetig.")
    return hints


def run(executor, names: list[str] | None = None) -> dict:
    """Kompletter Lauf: Checks → Urteil → Vorschlaege → Bericht (Vorschlaege only)."""
    results = run_checks(executor, names=names)
    verdict = evaluate(results)
    hints = optimization_hints(results)
    return {
        "status": "ok",
        "verdict": verdict,
        "checks": [r.to_dict() for r in results],
        "hints": hints,
        "note": "Optimierungen sind Vorschlaege fuer die Leitung – nichts wird automatisch geaendert.",
    }


def render(result: dict) -> str:
    """Lesbarer Bericht fuer Cockpit/Log."""
    lines = [f"Test-/Optimierungs-Gruppe – Urteil: {result['verdict']}"]
    for check in result["checks"]:
        mark = "✓" if check["ok"] else "✗"
        lines.append(f"  {mark} {check['name']}{' (kritisch)' if check['critical'] else ''}: {check['detail']}")
    lines.append("Vorschlaege:")
    lines.extend(f"  - {h}" for h in result["hints"])
    return "\n".join(lines)
