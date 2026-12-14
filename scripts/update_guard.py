"""Prueft die Freigabebedingungen fuer einen kontrollierten Update-Vorschlag.

Das Skript fuehrt niemals git pull, docker compose, Installation oder Deploy aus.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable, Mapping


def evaluate_update(
    *,
    branch: str,
    ci_status: str,
    backup_created: bool,
    confirmation: str | None,
    proposed_actions: Iterable[str] = (),
) -> dict[str, object]:
    actions = [
        action.strip()
        for action in proposed_actions
        if isinstance(action, str) and action.strip()
    ]
    allowed_actions = {"git_pull", "bootstrap_check", "backup_restore_ready"}
    unsafe_actions = sorted(set(actions) - allowed_actions)

    ready = (
        branch == "main"
        and ci_status == "passed"
        and backup_created
        and confirmation == "approved"
        and not unsafe_actions
    )
    return {
        "status": "ready" if ready else "blocked",
        "branch": branch,
        "ci_status": ci_status,
        "backup_created": backup_created,
        "confirmation": confirmation,
        "unsafe_actions": unsafe_actions,
        "executed": False,
        "deploy_allowed": ready,
        "recommendation": (
            "Freigegeben fuer einen manuellen, kontrollierten Host-Update-Lauf."
            if ready
            else "Kein Update ausfuehren; alle Gates muessen erfuellt sein."
        ),
    }


def evaluate_payload(payload: Mapping[str, object]) -> dict[str, object]:
    actions = payload.get("proposed_actions", [])
    if not isinstance(actions, list):
        actions = []
    return evaluate_update(
        branch=str(payload.get("branch", "")),
        ci_status=str(payload.get("ci_status", "")),
        backup_created=payload.get("backup_created") is True,
        confirmation=(
            payload.get("confirmation")
            if isinstance(payload.get("confirmation"), str)
            else None
        ),
        proposed_actions=[item for item in actions if isinstance(item, str)],
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Prueft Update-Gates, ohne einen Deploy auszufuehren."
    )
    parser.add_argument("--stdin-json", action="store_true")
    args = parser.parse_args()

    if not args.stdin_json:
        print(
            json.dumps(
                {
                    "status": "blocked",
                    "executed": False,
                    "recommendation": "JSON-Eingabe mit --stdin-json bereitstellen.",
                },
                ensure_ascii=False,
            )
        )
        return 2

    import sys

    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError as error:
        print(
            json.dumps(
                {"status": "blocked", "executed": False, "message": str(error)},
                ensure_ascii=False,
            )
        )
        return 2
    if not isinstance(payload, dict):
        print(
            json.dumps(
                {"status": "blocked", "executed": False, "message": "JSON-Objekt erwartet."},
                ensure_ascii=False,
            )
        )
        return 2
    print(json.dumps(evaluate_payload(payload), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
