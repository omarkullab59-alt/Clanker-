"""MNS-Kern: der Orchestrator der Ministeriums-Neuronales-Schiff-Methode.

Setzt die vier evidenzbasierten Prinzipien aus dem Architektur-Leitbild um:

1. **Flacher zentraler Orchestrator** – eine Leitung verteilt, statt tiefer Kette.
2. **Kontext-Isolation pro Worker** – jeder Worker sieht nur seinen Teil.
3. **Routing nach Aufgabentyp** – Tiefe → ein Agent; Breite → paralleler
   Fan-out + Aggregation.
4. **Mehrstufige Verifikation** – Einheit → Integration → final.

Alles injizierbar (``worker``, ``llm_call``, ``verifier``), damit es ohne Netz
in der Sandbox laeuft. Der ``trace`` macht den Signalfluss sichtbar.
"""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

# Marker, die auf eine aufteilbare (parallelisierbare) Aufgabe hindeuten.
_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+(.*)$")


@dataclass
class Trace:
    """Protokoll des Signalflusses durch das Netz."""

    stages: list[dict] = field(default_factory=list)

    def add(self, stage: str, **data) -> None:
        self.stages.append({"stage": stage, **data})

    def as_list(self) -> list[dict]:
        return list(self.stages)


# --- Eingang: Klassifikation & Zerlegung ----------------------------------


def split_task(task: str) -> list[str]:
    """Zerlegt eine Aufgabe konservativ in Teilaufgaben.

    Nur bei klaren Listen-Signalen: Aufzaehlungszeilen, Nummerierung,
    Semikolons oder mehrere Fragen. Sonst bleibt es eine Aufgabe (keine
    Falsch-Teilung normaler Saetze).
    """
    if not isinstance(task, str):
        raise TypeError("task muss ein String sein")
    text = task.strip()
    if not text:
        return []

    # 1) Zeilenweise Aufzaehlung/Nummerierung.
    bullets = []
    for line in text.splitlines():
        match = _BULLET.match(line)
        if match and match.group(1).strip():
            bullets.append(match.group(1).strip())
    if len(bullets) > 1:
        return bullets

    # 2) Semikolon-Liste.
    if ";" in text:
        parts = [p.strip() for p in text.split(";") if len(p.strip()) > 3]
        if len(parts) > 1:
            return parts

    # 3) Mehrere Fragen.
    if text.count("?") > 1:
        parts = [p.strip() + "?" for p in text.split("?") if len(p.strip()) > 3]
        if len(parts) > 1:
            return parts

    return [text]


def classify_task(task: str, llm_call=None) -> dict:
    """Entscheidet Tiefe vs. Breite.

    Standard: deterministisch ueber ``split_task`` (mehr als eine Teilaufgabe →
    Breite). Ein optionaler ``llm_call(task) -> "depth"|"breadth"`` darf
    uebersteuern; liefert er etwas Unerwartetes, gilt die Heuristik.
    """
    subtasks = split_task(task)
    mode = "breadth" if len(subtasks) > 1 else "depth"
    reason = (
        f"{len(subtasks)} Teilaufgaben erkannt" if mode == "breadth" else "eine zusammenhaengende Aufgabe"
    )
    if llm_call is not None:
        try:
            hint = str(llm_call(task)).strip().lower()
        except Exception:  # noqa: BLE001 - LLM-Hinweis ist optional
            hint = ""
        if hint in {"depth", "breadth"}:
            mode = hint
            reason = "vom Modell klassifiziert"
            if mode == "breadth" and len(subtasks) <= 1:
                subtasks = [task.strip()]
    return {"mode": mode, "reason": reason, "subtasks": subtasks}


# --- Kontext-Isolation ----------------------------------------------------


def isolate_context(subtask: str, shared: dict | None = None) -> dict:
    """Baut den minimalen Kontext fuer EINEN Worker (Prinzip 2).

    Der Worker bekommt nur seine Teilaufgabe und ausdruecklich geteilte Fakten –
    nie die Teilaufgaben der Geschwister.
    """
    context = {"subtask": subtask}
    if shared:
        context["shared"] = dict(shared)
    return context


# --- Worker-Ausfuehrung ---------------------------------------------------


def _safe_worker(worker, subtask: str, context: dict) -> dict:
    try:
        result = worker(subtask, context)
        return {"subtask": subtask, "status": "ok", "result": str(result)}
    except Exception as error:  # noqa: BLE001 - ein Worker-Fehler darf das Netz nicht reissen
        return {"subtask": subtask, "status": "error", "result": "", "error": repr(error)}


def run_depth(task: str, worker, shared: dict | None = None, trace: Trace | None = None) -> list[dict]:
    """Tiefe: ein einzelner Worker mit fokussiertem, isoliertem Kontext."""
    context = isolate_context(task, shared)
    if trace:
        trace.add("worker", mode="depth", subtask=task, context_keys=sorted(context))
    return [_safe_worker(worker, task, context)]


def run_breadth(
    subtasks: list[str],
    worker,
    shared: dict | None = None,
    max_workers: int = 3,
    trace: Trace | None = None,
) -> list[dict]:
    """Breite: beschraenkt paralleler Fan-out, Reihenfolge bleibt erhalten."""
    contexts = [isolate_context(s, shared) for s in subtasks]
    if trace:
        for sub, ctx in zip(subtasks, contexts, strict=True):
            trace.add("worker", mode="breadth", subtask=sub, context_keys=sorted(ctx))
    workers = max(1, min(max_workers, len(subtasks)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda pair: _safe_worker(worker, pair[0], pair[1]),
                                zip(subtasks, contexts, strict=True)))
    return results


# --- Aggregation & Verifikation -------------------------------------------


def aggregate(results: list[dict]) -> str:
    """Setzt Worker-Ergebnisse zusammen, ohne einen Einzelkontext aufzublaehen."""
    good = [r["result"] for r in results if r["status"] == "ok" and r["result"]]
    return "\n\n".join(good)


def verify(task: str, results: list[dict], output: str, verifier=None) -> dict:
    """Mehrstufig: Einheit (pro Worker) → Integration → final.

    ``verifier(task, output) -> bool`` ist optional; fehlt er, prueft eine
    Heuristik nur, dass eine nicht leere Ausgabe entstand.
    """
    unit = all(r["status"] == "ok" for r in results) and bool(results)
    integration = bool(output.strip())
    if verifier is not None:
        try:
            final = bool(verifier(task, output))
        except Exception:  # noqa: BLE001 - Verifier-Fehler = nicht bestanden
            final = False
    else:
        final = integration
    return {"unit": unit, "integration": integration, "final": final, "ok": unit and integration and final}


# --- Orchestrierung -------------------------------------------------------


def orchestrate(
    task: str,
    worker,
    llm_call=None,
    verifier=None,
    shared: dict | None = None,
    max_workers: int = 3,
) -> dict:
    """Fuehrt eine Aufgabe durch das MNS-Netz und gibt Ergebnis + Trace zurueck.

    ``worker(subtask, context) -> str`` ist der Ministeriums-Arbeiter (injizierbar).
    """
    if not isinstance(task, str) or not task.strip():
        raise ValueError("task darf nicht leer sein")

    trace = Trace()
    trace.add("input", task=task.strip())

    classification = classify_task(task, llm_call=llm_call)
    mode = classification["mode"]
    subtasks = classification["subtasks"]
    trace.add("classify", mode=mode, reason=classification["reason"], subtasks=len(subtasks))

    if mode == "breadth":
        trace.add("route", mode="breadth", workers=min(max_workers, len(subtasks)))
        results = run_breadth(subtasks, worker, shared=shared, max_workers=max_workers, trace=trace)
    else:
        trace.add("route", mode="depth", workers=1)
        results = run_depth(task.strip(), worker, shared=shared, trace=trace)

    output = aggregate(results)
    trace.add("aggregate", chars=len(output), from_workers=len(results))

    verification = verify(task, results, output, verifier=verifier)
    trace.add("verify", **verification)

    return {
        "status": "ok" if verification["ok"] else "unverified",
        "mode": mode,
        "task": task.strip(),
        "output": output,
        "results": results,
        "verification": verification,
        "trace": trace.as_list(),
    }


def render_trace(result: dict) -> str:
    """Macht den Signalfluss als Text lesbar (fuer Demo/Debug)."""
    lines = [f"MNS-Lauf: {result['task']!r}  →  Modus: {result['mode']}"]
    for step in result["trace"]:
        stage = step["stage"]
        if stage == "input":
            lines.append("  [Eingang] Aufgabe erfasst")
        elif stage == "classify":
            lines.append(f"  [Klassifikation] {step['mode']} – {step['reason']} ({step['subtasks']} Teil(e))")
        elif stage == "route":
            lines.append(f"  [Routing] {step['mode']}, {step['workers']} Worker")
        elif stage == "worker":
            lines.append(f"    [Worker/{step['mode']}] {step['subtask'][:50]!r}  Kontext={step['context_keys']}")
        elif stage == "aggregate":
            lines.append(f"  [Aggregation] {step['from_workers']} Ergebnisse → {step['chars']} Zeichen")
        elif stage == "verify":
            lines.append(
                f"  [Verifikation] Einheit={step['unit']} Integration={step['integration']} "
                f"final={step['final']} → ok={step['ok']}"
            )
    return "\n".join(lines)
