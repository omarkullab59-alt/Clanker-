"""Offline-Blueprint fuer die Claude-CEO-/Connector-Schicht.

Diese Datei bewertet nur Vorschlaege und erzeugt Freigabestatus.
Sie fuehrt keine Skills aus, oeffnet keine Ports und verwendet keine API-Keys.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable, Mapping

IRREVERSIBLE_ACTIONS = {
    "delete",
    "deploy",
    "merge",
    "publish",
    "public_port",
    "spend_money",
}


def evaluate_module_run(
    *,
    module: str,
    goal: str,
    proposed_actions: Iterable[str],
    confirmation: str | None = None,
    evidence: Iterable[str] = (),
) -> dict[str, object]:
    """Erzeugt eine neutrale Pruefung und legt ein Freigabegate fest."""
    clean_actions = [
        action.strip()
        for action in proposed_actions
        if isinstance(action, str) and action.strip()
    ]
    clean_evidence = [
        item.strip()
        for item in evidence
        if isinstance(item, str) and item.strip()
    ]

    normalized = [
        action.casefold().replace("-", "_").replace(" ", "_")
        for action in clean_actions
    ]
    requires_confirmation = any(
        irreversible in action
        for irreversible in IRREVERSIBLE_ACTIONS
        for action in normalized
    )
    blocked = (
        not isinstance(module, str)
        or not module.strip()
        or not isinstance(goal, str)
        or not goal.strip()
    )

    if blocked:
        status = "invalid"
        recommendation = "Auftrag mit Modulnamen und klarer Zielbeschreibung wiederholen."
        gate = "not_required"
    elif requires_confirmation and confirmation != "approved":
        status = "needs_confirmation"
        recommendation = "Keine Ausfuehrung: explizite Freigabe fuer sicherheitskritische Aktion einholen."
        gate = "pending"
    else:
        status = "ready"
        recommendation = "Pruefbare, reversible Ausfuehrung vorbereiten; Ergebnis erfassen."
        gate = "approved" if requires_confirmation else "not_required"

    return {
        "status": status,
        "module": module.strip() if isinstance(module, str) else "",
        "goal": goal.strip() if isinstance(goal, str) else "",
        "proposed_actions": clean_actions,
        "evidence": clean_evidence,
        "requires_confirmation": requires_confirmation,
        "confirmation_gate": gate,
        "recommendation": recommendation,
    }


def evaluate_payload(payload: Mapping[str, object]) -> dict[str, object]:
    """Validiert JSON-kompatible Eingaben und delegiert an die reine Prueffunktion."""
    proposed_actions = payload.get("proposed_actions", [])
    evidence = payload.get("evidence", [])
    if not isinstance(proposed_actions, list):
        proposed_actions = []
    if not isinstance(evidence, list):
        evidence = []

    return evaluate_module_run(
        module=str(payload.get("module", "")),
        goal=str(payload.get("goal", "")),
        proposed_actions=[
            item for item in proposed_actions if isinstance(item, str)
        ],
        confirmation=(
            payload.get("confirmation")
            if isinstance(payload.get("confirmation"), str)
            else None
        ),
        evidence=[item for item in evidence if isinstance(item, str)],
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Bewertet einen Modul-Lauf offline und ohne Ausfuehrung."
    )
    parser.add_argument("--stdin-json", action="store_true")
    args = parser.parse_args()

    payload = json.load(sys.stdin) if args.stdin_json else {}
    if not isinstance(payload, dict):
        print(
            json.dumps(
                {
                    "status": "invalid",
                    "recommendation": "JSON-Objekt erwartet.",
                },
                ensure_ascii=False,
            )
        )
        return 2

    print(json.dumps(evaluate_payload(payload), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
