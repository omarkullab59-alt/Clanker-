"""Manager-Schicht fuer MNS: prueft Worker-Ergebnisse und fordert Nachbesserung.

Ein Manager umhuellt einen Ministeriums-Worker: der Worker arbeitet, der Manager
prueft das Ergebnis gegen die Teilaufgabe und fordert bei Maengeln eine
**begrenzte** Nachbesserung an (bounded, kein Endlos-Loop). Das deckt die laut
Forschung haeufigste Luecke (zu wenig Verifikation).

``checker(subtask, result) -> (ok, note)`` ist injizierbar. Die Manager-Notiz
landet im isolierten Kontext des naechsten Versuchs (``context['manager_note']``),
nie in den Teilaufgaben anderer Worker.
"""

from __future__ import annotations


def default_checker(subtask: str, result: str) -> tuple[bool, str]:
    """Minimalpruefung: nicht leer und keine Fehler-/Unavailable-Markierung."""
    text = (result or "").strip()
    ok = bool(text) and not text.startswith("[")
    note = "" if ok else "Ergebnis leer oder nicht verwertbar – bitte vollstaendig neu beantworten."
    return ok, note


def managed_worker(worker, checker=None, max_rounds: int = 2):
    """Umhuellt einen Worker mit Pruefung + bounded Nachbesserung.

    Gibt einen Worker ``(subtask, context) -> str`` zurueck, der mit dem
    Orchestrator kompatibel ist.
    """
    if max_rounds < 1:
        raise ValueError("max_rounds muss >= 1 sein")
    check = checker or default_checker

    def wrapped(subtask: str, context: dict) -> str:
        note = ""
        result = ""
        for _ in range(max_rounds):
            ctx = dict(context)
            if note:
                ctx["manager_note"] = note
            result = worker(subtask, ctx)
            ok, note = check(subtask, result)
            if ok:
                return result
        return result

    return wrapped
