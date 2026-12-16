"""Mess-Harness für die Clanker-Optimierung (Baseline + Vorher/Nachher).

Grundsatz: Erst messen, dann optimieren – und nur Zahlen behaupten, die wirklich
gemessen wurden. Token-Angaben sind klar als Schätzung gekennzeichnet
(≈4 Zeichen/Token), solange die Anbieter keine echte Nutzung zurückliefern.

Alles ist injizierbar (eigene Funktionen, eigene Uhr), damit Tests OHNE Netz
laufen. Der Live-Modus misst gegen das lokale Cockpit (127.0.0.1).
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

TOKEN_NOTE = "tokens sind Schätzungen (~4 Zeichen/Token), bis Anbieter echte Nutzung liefern"


def estimate_tokens(text: str) -> int:
    """Grobe, ehrliche Token-Schätzung für de/en-Mischtext (~4 Zeichen/Token)."""
    cleaned = (text or "").strip()
    if not cleaned:
        return 0
    return max(1, round(len(cleaned) / 4))


@dataclass
class Measurement:
    name: str
    seconds: float
    input_tokens: int
    output_tokens: int
    ok: bool
    error: str | None = None
    note: str = TOKEN_NOTE


def measure(
    name: str,
    func: Callable[[], Any],
    *,
    prompt: str = "",
    clock: Callable[[], float] = time.perf_counter,
) -> Measurement:
    """Misst eine Operation: End-to-End-Zeit, geschätzte In-/Out-Tokens, Erfolg."""
    start = clock()
    output: Any = ""
    ok = True
    error: str | None = None
    try:
        output = func()
    except Exception as exc:  # noqa: BLE001 - das Harness soll jeden Fehler protokollieren
        ok = False
        error = f"{type(exc).__name__}: {exc}"
    seconds = clock() - start

    if isinstance(output, str):
        text_out = output
    elif output in (None, ""):
        text_out = ""
    else:
        text_out = json.dumps(output, ensure_ascii=False)

    return Measurement(
        name=name,
        seconds=round(seconds, 4),
        input_tokens=estimate_tokens(prompt),
        output_tokens=estimate_tokens(text_out),
        ok=ok,
        error=error,
    )


def run_suite(cases: Sequence[dict[str, Any]], *, clock: Callable[[], float] = time.perf_counter) -> list[Measurement]:
    """Führt mehrere Fälle aus. Jeder Fall: {name, func, prompt?}."""
    results: list[Measurement] = []
    for case in cases:
        results.append(
            measure(case["name"], case["func"], prompt=case.get("prompt", ""), clock=clock)
        )
    return results


def to_markdown(results: Sequence[Measurement]) -> str:
    lines = ["| Fall | Zeit (s) | In-Tok~ | Out-Tok~ | OK |", "|---|---|---|---|---|"]
    for m in results:
        lines.append(
            f"| {m.name} | {m.seconds} | {m.input_tokens} | {m.output_tokens} | {'✓' if m.ok else '✗'} |"
        )
    return "\n".join(lines)


def save_report(results: Sequence[Measurement], path: str | Path) -> list[dict[str, Any]]:
    data = [asdict(m) for m in results]
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def compare_baseline(
    before: Sequence[Measurement], after: Sequence[Measurement]
) -> list[dict[str, Any]]:
    """Vergleicht zwei Läufe pro Fall: prozentuale Änderung bei Zeit und Output-Tokens
    (negativ = Verbesserung)."""
    index = {m.name: m for m in before}
    report: list[dict[str, Any]] = []
    for new in after:
        old = index.get(new.name)
        if old is None:
            report.append({"name": new.name, "note": "kein Baseline-Wert"})
            continue

        def pct(old_value: float, new_value: float) -> float | None:
            if old_value == 0:
                return None
            return round((new_value - old_value) / old_value * 100, 1)

        report.append(
            {
                "name": new.name,
                "seconds_before": old.seconds,
                "seconds_after": new.seconds,
                "seconds_change_pct": pct(old.seconds, new.seconds),
                "out_tokens_before": old.output_tokens,
                "out_tokens_after": new.output_tokens,
                "out_tokens_change_pct": pct(old.output_tokens, new.output_tokens),
            }
        )
    return report


# --- Live-Modus: gegen das lokale Cockpit messen -----------------------------

def cockpit_chat(message: str, *, base_url: str = "http://127.0.0.1:18790", timeout: float = 60.0) -> str:
    request = urllib.request.Request(
        base_url + "/api/chat",
        data=json.dumps({"message": message}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8")).get("reply", "")


DEFAULT_PROMPTS = [
    "Fasse in zwei Sätzen zusammen, was Public Management ist.",
    "Erkläre kurz den Unterschied zwischen qualitativer und quantitativer Forschung.",
    "Nenne drei typische Prüfungsfallen in der Verwaltungswissenschaft.",
]


def live_suite(base_url: str = "http://127.0.0.1:18790") -> list[Measurement]:
    cases = [
        {"name": f"chat_{i + 1}", "func": (lambda p=p: cockpit_chat(p, base_url=base_url)), "prompt": p}
        for i, p in enumerate(DEFAULT_PROMPTS)
    ]
    return run_suite(cases)


def main() -> int:
    parser = argparse.ArgumentParser(description="Clanker Mess-Harness (Baseline/Vergleich).")
    parser.add_argument("--live", action="store_true", help="Gegen das lokale Cockpit messen.")
    parser.add_argument("--base-url", default="http://127.0.0.1:18790")
    parser.add_argument("--out", default="bench/baseline.json", help="Report-Datei (JSON).")
    args = parser.parse_args()

    if not args.live:
        print(
            json.dumps(
                {
                    "status": "info",
                    "message": "Ohne --live wird nichts gemessen. --live misst gegen das Cockpit "
                    "(Server + Key nötig).",
                },
                ensure_ascii=False,
            )
        )
        return 0

    results = live_suite(args.base_url)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    save_report(results, args.out)
    print(to_markdown(results))
    print(f"\nReport gespeichert: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
