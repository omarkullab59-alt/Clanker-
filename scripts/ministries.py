"""Ministerien: echte Worker fuer den MNS-Orchestrator.

Verbindet den Orchestrator (``scripts/orchestrator.py``) mit den vorhandenen
Faehigkeiten. Jede Teilaufgabe wird ueber ``route_ministry`` zum passenden
Ministerium geleitet und mit isoliertem Kontext ausgefuehrt (MNS-Prinzip 2+3).

Die echten Worker importieren ihre Abhaengigkeiten **lazy** und geben bei
Nichterreichbarkeit einen klaren Text zurueck, statt zu stuerzen – so faellt ein
Ministerium sauber aus, ohne das Netz zu reissen. Registry und Router sind
injizierbar, damit Tests ohne Netz/Keys laufen.
"""

from __future__ import annotations

import sys
from pathlib import Path

from scripts import orchestrator

ROOT = Path(__file__).resolve().parents[1]

# Stichwort -> Ministerium. Erste Uebereinstimmung gewinnt; sonst der Default.
_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("papers", ("paper", "studie", "studien", "arxiv", "journal", "veroeffentlich", "veröffentlich")),
    ("knowledge", ("wikipedia", "was ist", "wer ist", "definition", "hintergrund", "geschichte von")),
]
DEFAULT_MINISTRY = "llm"


def route_ministry(subtask: str, default: str = DEFAULT_MINISTRY) -> str:
    """Waehlt anhand von Stichworten das zustaendige Ministerium."""
    low = f" {subtask.lower()} "
    for name, keywords in _KEYWORDS:
        if any(k in low for k in keywords):
            return name
    return default


# --- Echte Ministeriums-Worker (lazy, graceful) ---------------------------


def _ensure_root() -> None:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))


def llm_worker(subtask: str, context: dict) -> str:
    """Allrounder-Ministerium: freier LiteLLM-Router."""
    _ensure_root()
    from scripts.cockpit_server import LLM_ERRORS, ask_litellm, llm_enabled

    if not llm_enabled():
        return "[Ministerium LLM nicht erreichbar]"
    try:
        return ask_litellm(subtask)
    except LLM_ERRORS:
        return "[Ministerium LLM Fehler]"


def knowledge_worker(subtask: str, context: dict) -> str:
    """Wissen-Ministerium: Wikipedia-Zusammenfassung mit Quelle."""
    _ensure_root()
    from scripts import knowledge

    try:
        result = knowledge.lookup(subtask)
    except knowledge.KnowledgeError:
        return "[Ministerium Wissen nicht erreichbar]"
    if result.get("status") != "ok":
        return result.get("message", "[Wissen: kein Treffer]")
    title = result.get("title", "")
    summary = result.get("summary", "")
    url = result.get("url", "")
    return f"{title}: {summary}\nQuelle: {url}".strip()


def papers_worker(subtask: str, context: dict) -> str:
    """Paper-Ministerium: arXiv/OpenAlex-Treffer."""
    _ensure_root()
    from scripts import knowledge

    try:
        result = knowledge.papers_lookup(subtask)
    except knowledge.KnowledgeError:
        return "[Ministerium Paper nicht erreichbar]"
    results = result.get("results") or []
    if not results:
        return "[Paper: keine Treffer]"
    lines = []
    for item in results[:3]:
        title = item.get("title", "")
        url = item.get("url", "")
        lines.append(f"- {title} ({url})")
    return "\n".join(lines)


def default_registry() -> dict:
    """Standard-Zuordnung Ministeriumsname -> Worker."""
    return {
        "llm": llm_worker,
        "knowledge": knowledge_worker,
        "papers": papers_worker,
    }


def dispatch(subtask: str, context: dict, registry: dict | None = None, router=route_ministry) -> str:
    """Leitet eine Teilaufgabe an ihr Ministerium und ruft dessen Worker auf."""
    reg = registry or default_registry()
    name = router(subtask)
    worker = reg.get(name) or reg.get(DEFAULT_MINISTRY)
    if worker is None:
        return "[kein Ministerium verfuegbar]"
    return worker(subtask, context)


def make_dispatcher(registry: dict | None = None, router=route_ministry):
    """Baut einen Orchestrator-Worker, der je Teilaufgabe das Ministerium waehlt."""

    def worker(subtask: str, context: dict) -> str:
        return dispatch(subtask, context, registry=registry, router=router)

    return worker


def run_mns(
    task: str,
    registry: dict | None = None,
    router=route_ministry,
    llm_call=None,
    verifier=None,
    shared: dict | None = None,
    max_workers: int = 3,
    manage: bool = False,
    checker=None,
    manager_rounds: int = 2,
) -> dict:
    """Fuehrt eine Aufgabe durch MNS mit echten (oder injizierten) Ministerien.

    Mit ``manage=True`` wird jeder Ministeriums-Worker vom Manager umhuellt
    (Pruefung + bounded Nachbesserung).
    """
    worker = make_dispatcher(registry=registry, router=router)
    if manage:
        from scripts.manager import managed_worker

        worker = managed_worker(worker, checker=checker, max_rounds=manager_rounds)
    return orchestrator.orchestrate(
        task,
        worker,
        llm_call=llm_call,
        verifier=verifier,
        shared=shared,
        max_workers=max_workers,
    )
