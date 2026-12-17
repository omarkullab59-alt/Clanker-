"""Code-Skill fuer Clanker.

Top-Level-Codegenerierung in vielen Sprachen plus ein abgesichertes
Sandbox-Ausfuehren. Ausfuehren ist standardmaessig GESPERRT (Gate):
Ohne ausdrueckliche Bestaetigung (``allow_run=True``) wird kein Code
ausgefuehrt, sondern nur ein Plan samt Sicherheitsbericht zurueckgegeben.

Regeln (siehe CLAUDE.md):
- Keine KI-Kosten: Generierung laeuft ueber den vorhandenen LiteLLM-Router
  (gemini-free / groq-free), per injizierbarem ``llm_call`` testbar.
- Sicherheitskritisches/Unumkehrbares nur mit Bestaetigung.
- Sandbox nur im Temp-Verzeichnis; CPU-, Speicher- und Wanduhr-Limits.
- Netz wird im Lauf best-effort unterbunden (Proxy-Variablen entfernt) und
  vom statischen Scanner als blockierend markiert; eine harte Netz-Isolation
  ohne Kernel-Namespaces ist nicht garantiert (siehe SKILL.md).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

try:  # Ressourcenlimits gibt es nur auf POSIX.
    import resource
except ImportError:  # pragma: no cover - Windows-Fallback
    resource = None  # type: ignore[assignment]

ROOT = Path(__file__).resolve().parents[3]

# --- Sprachen -------------------------------------------------------------

# Pro Sprache: Dateiendung, Kommentarpraefix, benoetigte Programme,
# optionaler Kompilierbefehl und der Ausfuehrbefehl. {src} = Quelldatei,
# {exe} = kompilierte Datei. Isolation: Python mit -I, Node ohne Addons.


@dataclass(frozen=True)
class LanguageSpec:
    name: str
    extension: str
    comment: str
    run: list[str]
    binaries: tuple[str, ...]
    compile: list[str] | None = None


LANGUAGES: dict[str, LanguageSpec] = {
    "python": LanguageSpec(
        name="python",
        extension=".py",
        comment="#",
        binaries=("python3",),
        run=["python3", "-I", "-B", "{src}"],
    ),
    "javascript": LanguageSpec(
        name="javascript",
        extension=".js",
        comment="//",
        binaries=("node",),
        run=["node", "{src}"],
    ),
    "bash": LanguageSpec(
        name="bash",
        extension=".sh",
        comment="#",
        binaries=("bash",),
        run=["bash", "{src}"],
    ),
    "c": LanguageSpec(
        name="c",
        extension=".c",
        comment="//",
        binaries=("gcc",),
        compile=["gcc", "-O2", "-std=c11", "{src}", "-o", "{exe}"],
        run=["{exe}"],
    ),
}

# Hinweise fuer die Sprach-Erkennung aus einer Aufgabenbeschreibung.
_LANGUAGE_HINTS: list[tuple[str, tuple[str, ...]]] = [
    ("python", ("python", "pandas", "numpy", "django", "flask", "pytest")),
    ("javascript", ("javascript", "js", "node", "typescript", "react", "vue")),
    ("bash", ("bash", "shell", "shellskript", "shell-skript", "sh-skript")),
    ("c", (" c ", "c-programm", "in c", "gcc", "pointer")),
]

DEFAULT_LANGUAGE = "python"

# --- Modell-Routing -------------------------------------------------------
# Verschiedene Phasen duerfen verschiedene (kostenlose) Modelle nutzen:
# Planen braucht grossen Kontext, Ausfuehren/Generieren Tempo, Review am besten
# ein ANDERES Modell als die Generierung (der Pruefer soll nicht der Autor sein).
# Alles ueber Umgebungsvariablen steuerbar; ohne Wert bleibt der Router-Standard.
_PHASE_ENV = {
    "plan": "CLANKER_MODEL_PLAN",
    "generate": "CLANKER_MODEL_CODE",
    "revise": "CLANKER_MODEL_CODE",
    "review": "CLANKER_MODEL_REVIEW",
}


def model_for(phase: str, default: str | None = None) -> str | None:
    """Waehlt das Modell fuer eine Phase aus der Umgebung; sonst ``default``.

    Phasen: ``plan``, ``generate``, ``revise``, ``review``. So kann z. B. der
    Review-Schritt bewusst auf einem anderen Modell laufen als die Generierung.
    """
    env = _PHASE_ENV.get(phase)
    if env:
        value = os.environ.get(env)
        if value and value.strip():
            return value.strip()
    return default


def supported_languages() -> list[str]:
    """Namen aller bekannten Sprachen (unabhaengig von Verfuegbarkeit)."""
    return sorted(LANGUAGES)


def available_languages() -> list[str]:
    """Sprachen, deren Programme auf diesem System tatsaechlich vorhanden sind."""
    out = []
    for name, spec in LANGUAGES.items():
        if all(shutil.which(b) for b in spec.binaries):
            out.append(name)
    return sorted(out)


def detect_language(task: str, default: str = DEFAULT_LANGUAGE) -> str:
    """Rät die Sprache anhand von Stichworten; sonst ``default``."""
    if not isinstance(task, str):
        raise TypeError("task muss ein String sein")
    low = f" {task.lower()} "
    for lang, hints in _LANGUAGE_HINTS:
        if any(h in low for h in hints):
            return lang
    return default


# --- Statischer Sicherheits-Scanner --------------------------------------


@dataclass(frozen=True)
class SafetyFinding:
    category: str
    severity: str  # "block" oder "warn"
    pattern: str
    line: int


@dataclass
class SafetyReport:
    findings: list[SafetyFinding] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return any(f.severity == "block" for f in self.findings)

    def to_dict(self) -> dict:
        return {
            "blocked": self.blocked,
            "findings": [
                {
                    "category": f.category,
                    "severity": f.severity,
                    "pattern": f.pattern,
                    "line": f.line,
                }
                for f in self.findings
            ],
        }


# (Regex, Kategorie, Schweregrad). Gross-/Kleinschreibung wird ignoriert.
_SCAN_RULES: list[tuple[str, str, str]] = [
    # Netz
    (r"\b(import\s+socket|socket\.socket)\b", "netz", "block"),
    (r"\b(import\s+requests|requests\.(get|post|put|delete))\b", "netz", "block"),
    (r"\burllib\.request\b", "netz", "block"),
    (r"\bhttp\.client\b", "netz", "block"),
    (r"\b(fetch\s*\(|XMLHttpRequest|axios)\b", "netz", "block"),
    (r"\brequire\s*\(\s*['\"](http|https|net|dgram)['\"]\s*\)", "netz", "block"),
    (r"\b(curl|wget|nc|netcat| nc )\b", "netz", "block"),
    # Prozess / System
    (r"\bos\.system\s*\(", "prozess", "block"),
    (r"\bsubprocess\.(run|call|Popen|check_output)\s*\(", "prozess", "block"),
    (r"\bos\.(popen|fork|exec[lv])\b", "prozess", "block"),
    (r"\bchild_process\b", "prozess", "block"),
    (r"\b(eval|exec)\s*\(", "prozess", "warn"),
    (r"\b__import__\s*\(", "prozess", "warn"),
    # Dateisystem / destruktiv
    (r"\brm\s+-[rf]", "dateisystem", "block"),
    (r"\bshutil\.rmtree\s*\(", "dateisystem", "block"),
    (r"\bos\.(remove|unlink|rmdir)\s*\(", "dateisystem", "block"),
    (r"\b(unlinkSync|rmSync|rmdirSync)\s*\(", "dateisystem", "block"),
    (r">\s*/dev/sd|mkfs|dd\s+if=", "dateisystem", "block"),
    # Rechte / Eskalation
    (r"\b(sudo|chmod\s+\d|chown|setuid)\b", "rechte", "block"),
]

_COMPILED_RULES = [(re.compile(rx, re.IGNORECASE), cat, sev) for rx, cat, sev in _SCAN_RULES]


def scan_code(code: str, language: str = DEFAULT_LANGUAGE) -> SafetyReport:
    """Durchsucht Code statisch nach gefaehrlichen Mustern.

    Liefert einen Bericht; ``blocked`` ist True, sobald ein ``block``-Fund
    auftritt. Der Scan ist bewusst konservativ (eher Fehlalarm als Lecks).
    """
    if not isinstance(code, str):
        raise TypeError("code muss ein String sein")
    report = SafetyReport()
    lines = code.splitlines()
    for idx, raw in enumerate(lines, start=1):
        for rx, cat, sev in _COMPILED_RULES:
            if rx.search(raw):
                report.findings.append(
                    SafetyFinding(category=cat, severity=sev, pattern=rx.pattern, line=idx)
                )
    return report


# --- Codegenerierung (CEO-/Router-Schicht) --------------------------------

_CODE_SYSTEM_PROMPT = (
    "Du bist ein praeziser Programmier-Assistent. Antworte mit genau einem "
    "Codeblock in der gewuenschten Sprache, ohne Erklaerung davor oder danach. "
    "Kein Netzzugriff, keine destruktiven Dateisystem- oder Systembefehle."
)

_FENCE = re.compile(r"```[a-zA-Z0-9_+-]*\n(.*?)```", re.DOTALL)


def _default_llm_call(message: str, model: str | None, system_prompt: str | None) -> str:
    """Faellt auf den Cockpit-Router zurueck (nur wenn kein llm_call injiziert)."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from scripts.cockpit_server import ask_litellm

    return ask_litellm(message, model=model, system_prompt=system_prompt)


def strip_code_fences(text: str) -> str:
    """Holt den Inhalt des ersten Codeblocks; sonst den getrimmten Text."""
    if not isinstance(text, str):
        raise TypeError("text muss ein String sein")
    match = _FENCE.search(text)
    if match:
        return match.group(1).strip("\n")
    return text.strip()


def generate_code(
    task: str,
    language: str | None = None,
    llm_call=None,
    model: str | None = None,
) -> dict:
    """Erzeugt Code zu einer Aufgabe ueber den (injizierbaren) LLM-Aufruf.

    ``llm_call(message, model, system_prompt) -> str``. Ohne Injektion wird der
    lokale LiteLLM-Router (kostenlose Modelle) verwendet.
    """
    if not isinstance(task, str) or not task.strip():
        raise ValueError("task darf nicht leer sein")
    lang = (language or detect_language(task)).lower()
    if lang not in LANGUAGES:
        raise ValueError(f"Sprache nicht unterstuetzt: {lang}")

    caller = llm_call or _default_llm_call
    chosen = model or model_for("generate")
    prompt = f"Sprache: {lang}\nAufgabe: {task.strip()}\nGib nur den Code zurueck."
    raw = caller(prompt, chosen, _CODE_SYSTEM_PROMPT)
    code = strip_code_fences(raw)
    return {
        "status": "ok" if code else "leer",
        "language": lang,
        "task": task.strip(),
        "code": code,
        "model": chosen,
    }


# --- Sandbox-Ausfuehrung --------------------------------------------------

_MAX_OUTPUT = 20_000  # Zeichen pro Stream


def _limit_resources(cpu_seconds: int, memory_mb: int):
    """Gibt eine preexec_fn zurueck, die CPU/Speicher begrenzt und die Session trennt."""

    def _apply():  # pragma: no cover - laeuft im Kindprozess
        if resource is not None:
            resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
            mem = memory_mb * 1024 * 1024
            try:
                resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
            except (ValueError, OSError):
                pass
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        os.setsid()

    return _apply


def _sandbox_env() -> dict:
    """Minimale Umgebung ohne Proxy-Variablen (best-effort Netz-Daempfung)."""
    keep = {"PATH", "LANG", "LC_ALL", "HOME", "TMPDIR"}
    env = {k: v for k, v in os.environ.items() if k in keep}
    env.setdefault("PATH", "/usr/local/bin:/usr/bin:/bin")
    return env


def _truncate(text: str) -> str:
    if len(text) > _MAX_OUTPUT:
        return text[:_MAX_OUTPUT] + "\n...[gekuerzt]"
    return text


def run_code(
    code: str,
    language: str = DEFAULT_LANGUAGE,
    allow_run: bool = False,
    timeout: float = 5.0,
    cpu_seconds: int = 5,
    memory_mb: int = 512,
    override_block: bool = False,
    stdin: str = "",
) -> dict:
    """Fuehrt Code in einer abgesicherten Sandbox aus – nur mit Bestaetigung.

    Gate: Ohne ``allow_run=True`` wird NICHTS ausgefuehrt. Dann kommt
    ``status="needs_confirmation"`` samt Sicherheitsbericht zurueck – der
    Aufrufer (bzw. der Nutzer) muss bewusst bestaetigen.

    Blockierende Sicherheitsfunde verhindern den Lauf, sofern nicht
    ``override_block=True`` ausdruecklich gesetzt ist.
    """
    if not isinstance(code, str) or not code.strip():
        raise ValueError("code darf nicht leer sein")
    lang = language.lower()
    if lang not in LANGUAGES:
        raise ValueError(f"Sprache nicht unterstuetzt: {lang}")
    spec = LANGUAGES[lang]

    report = scan_code(code, lang)

    if not allow_run:
        return {
            "status": "needs_confirmation",
            "language": lang,
            "safety": report.to_dict(),
            "hint": "Zum Ausfuehren allow_run=True setzen (Bestaetigung noetig).",
        }

    if report.blocked and not override_block:
        return {
            "status": "blocked",
            "language": lang,
            "safety": report.to_dict(),
            "hint": "Blockierende Sicherheitsfunde; nur mit override_block=True laufen lassen.",
        }

    missing = [b for b in spec.binaries if not shutil.which(b)]
    if missing:
        return {
            "status": "unavailable",
            "language": lang,
            "safety": report.to_dict(),
            "missing": missing,
        }

    workdir = tempfile.mkdtemp(prefix="clanker_code_")
    try:
        src = Path(workdir) / f"main{spec.extension}"
        src.write_text(code, encoding="utf-8")
        exe = Path(workdir) / "prog"
        env = _sandbox_env()
        preexec = _limit_resources(cpu_seconds, memory_mb) if resource is not None else None

        # Optionaler Kompilierschritt (z. B. C).
        if spec.compile:
            cmd = [p.format(src=str(src), exe=str(exe)) for p in spec.compile]
            try:
                comp = subprocess.run(
                    cmd,
                    cwd=workdir,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    preexec_fn=preexec,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                return {"status": "timeout", "language": lang, "stage": "compile"}
            if comp.returncode != 0:
                return {
                    "status": "compile_error",
                    "language": lang,
                    "stderr": _truncate(comp.stderr),
                    "returncode": comp.returncode,
                }

        run_cmd = [p.format(src=str(src), exe=str(exe)) for p in spec.run]
        try:
            proc = subprocess.run(
                run_cmd,
                cwd=workdir,
                env=env,
                input=stdin,
                capture_output=True,
                text=True,
                timeout=timeout,
                preexec_fn=preexec,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {"status": "timeout", "language": lang, "timeout": timeout}

        return {
            "status": "ok" if proc.returncode == 0 else "error",
            "language": lang,
            "returncode": proc.returncode,
            "stdout": _truncate(proc.stdout),
            "stderr": _truncate(proc.stderr),
            "safety": report.to_dict(),
        }
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


# --- CEO-Orchestrierung ---------------------------------------------------


def solve(
    task: str,
    language: str | None = None,
    allow_run: bool = False,
    llm_call=None,
    model: str | None = None,
    timeout: float = 5.0,
) -> dict:
    """Erzeugt Code und fuehrt ihn – falls bestaetigt – gleich gated aus.

    Ohne ``allow_run`` wird nur erzeugt und der Lauf bleibt als
    ``needs_confirmation`` offen; nichts wird ausgefuehrt.
    """
    generated = generate_code(task, language=language, llm_call=llm_call, model=model)
    if generated["status"] != "ok":
        return {"status": "generation_failed", "generation": generated}

    execution = run_code(
        generated["code"],
        language=generated["language"],
        allow_run=allow_run,
        timeout=timeout,
    )
    return {
        "status": execution["status"],
        "language": generated["language"],
        "task": generated["task"],
        "code": generated["code"],
        "execution": execution,
    }


# --- Selbst-Check: Syntax ohne Ausfuehren --------------------------------

# Syntax-Pruefbefehle, die den Code NICHT ausfuehren ({src} = Quelldatei).
_SYNTAX_CHECK: dict[str, list[str]] = {
    "javascript": ["node", "--check", "{src}"],
    "bash": ["bash", "-n", "{src}"],
    "c": ["gcc", "-fsyntax-only", "{src}"],
}


def check_code(code: str, language: str = DEFAULT_LANGUAGE) -> dict:
    """Prueft Code auf Syntax-/Parse-Fehler OHNE ihn auszufuehren (deterministisch).

    Kein LLM, kein Gate noetig – die Pruefbefehle parsen nur. Rueckgabe:
    ``{ok, language, errors}``. ``ok`` ist True/False, oder None wenn das
    noetige Programm fehlt (``unavailable``).
    """
    if not isinstance(code, str):
        raise TypeError("code muss ein String sein")
    lang = language.lower()
    if lang not in LANGUAGES:
        raise ValueError(f"Sprache nicht unterstuetzt: {lang}")

    if lang == "python":
        try:
            compile(code, "<clanker>", "exec")
        except SyntaxError as error:
            return {"ok": False, "language": lang, "errors": f"{error.msg} (Zeile {error.lineno})"}
        return {"ok": True, "language": lang, "errors": ""}

    spec = LANGUAGES[lang]
    cmd_tmpl = _SYNTAX_CHECK.get(lang)
    if cmd_tmpl is None:
        return {"ok": None, "language": lang, "errors": "kein Syntax-Check fuer diese Sprache"}
    if not shutil.which(cmd_tmpl[0]):
        return {"ok": None, "language": lang, "errors": f"{cmd_tmpl[0]} nicht vorhanden"}

    workdir = tempfile.mkdtemp(prefix="clanker_check_")
    try:
        src = Path(workdir) / f"main{spec.extension}"
        src.write_text(code, encoding="utf-8")
        cmd = [p.format(src=str(src)) for p in cmd_tmpl]
        try:
            proc = subprocess.run(
                cmd,
                cwd=workdir,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {"ok": None, "language": lang, "errors": "Syntax-Check Zeitlimit"}
        if proc.returncode == 0:
            return {"ok": True, "language": lang, "errors": ""}
        return {"ok": False, "language": lang, "errors": _truncate(proc.stderr or proc.stdout)}
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


# --- Test-getriebene Schleife --------------------------------------------

_REVISE_SYSTEM_PROMPT = (
    "Du bist ein praeziser Programmier-Assistent. Dir werden Code und die "
    "Fehlermeldung seines Testlaufs gegeben. Gib den KORRIGIERTEN, vollstaendigen "
    "Code als genau einen Codeblock zurueck, ohne Erklaerung. Kein Netzzugriff, "
    "keine destruktiven Datei- oder Systembefehle."
)


def _combine(code: str, tests: str) -> str:
    """Haengt die Tests an den Code (ein gemeinsames Quelldokument)."""
    return code.rstrip() + "\n\n" + tests.lstrip()


def revise_code(
    task: str,
    code: str,
    error: str,
    language: str = DEFAULT_LANGUAGE,
    llm_call=None,
    model: str | None = None,
) -> str:
    """Bittet den (injizierbaren) LLM um eine korrigierte Fassung nach einem Fehler."""
    caller = llm_call or _default_llm_call
    chosen = model or model_for("revise")
    prompt = (
        f"Sprache: {language}\nAufgabe: {task}\n\n"
        f"Aktueller Code:\n{code}\n\n"
        f"Fehler beim Testlauf:\n{error}\n\n"
        "Gib den korrigierten, vollstaendigen Code zurueck."
    )
    raw = caller(prompt, chosen, _REVISE_SYSTEM_PROMPT)
    return strip_code_fences(raw)


def solve_with_tests(
    task: str,
    tests: str,
    language: str | None = None,
    llm_call=None,
    model: str | None = None,
    allow_run: bool = False,
    max_rounds: int = 3,
    timeout: float = 5.0,
    review: bool = False,
) -> dict:
    """Test-getriebene Schleife: erzeugen -> Tests in der Sandbox -> bei Fehler ueberarbeiten.

    ``tests`` wird an den erzeugten Code gehaengt und mitausgefuehrt (z. B. ``assert``-
    Zeilen). Gate: Ohne ``allow_run=True`` wird nichts ausgefuehrt; es kommt nur die
    erste Generierung als ``needs_confirmation`` zurueck. Mit Bestaetigung laeuft die
    Schleife bis die Tests bestehen oder ``max_rounds`` erreicht ist.

    Mit ``review=True`` laeuft nach bestandenen Tests zusaetzlich ein
    Review-Pass (``review_code``) auf dem Review-Modell und haengt das Urteil
    unter ``review`` an das Ergebnis.
    """
    if not isinstance(tests, str) or not tests.strip():
        raise ValueError("tests darf nicht leer sein")
    if max_rounds < 1:
        raise ValueError("max_rounds muss >= 1 sein")

    generated = generate_code(task, language=language, llm_call=llm_call, model=model)
    if generated["status"] != "ok":
        return {"status": "generation_failed", "generation": generated}
    lang = generated["language"]
    code = generated["code"]

    if not allow_run:
        execution = run_code(_combine(code, tests), language=lang, allow_run=False)
        return {
            "status": "needs_confirmation",
            "language": lang,
            "task": generated["task"],
            "code": code,
            "execution": execution,
            "rounds": [],
        }

    rounds: list[dict] = []
    last_exec: dict | None = None
    for attempt in range(1, max_rounds + 1):
        # Schicht 1: billiger Syntax-Check OHNE Ausfuehren. Faellt der durch,
        # sparen wir den Sandbox-Lauf und bessern direkt aus den Parse-Fehlern nach.
        syntax = check_code(_combine(code, tests), lang)
        if syntax["ok"] is False:
            last_exec = {"status": "syntax_error", "stderr": syntax["errors"]}
            rounds.append({"attempt": attempt, "status": "syntax_error", "returncode": None})
            if attempt < max_rounds:
                revised = revise_code(
                    generated["task"], code, syntax["errors"],
                    language=lang, llm_call=llm_call, model=model,
                )
                if not revised:
                    break
                code = revised
                continue
            break

        last_exec = run_code(_combine(code, tests), language=lang, allow_run=True, timeout=timeout)
        rounds.append(
            {
                "attempt": attempt,
                "status": last_exec["status"],
                "returncode": last_exec.get("returncode"),
            }
        )
        if last_exec["status"] == "ok":
            result = {
                "status": "passed",
                "language": lang,
                "task": generated["task"],
                "code": code,
                "attempts": attempt,
                "rounds": rounds,
                "execution": last_exec,
            }
            if review:
                result["review"] = review_code(
                    generated["task"], code, language=lang, llm_call=llm_call, model=model
                )
            return result
        # Blockiert oder Sprache fehlt -> kein Nachbessern moeglich.
        if last_exec["status"] in {"blocked", "unavailable"}:
            break
        if attempt < max_rounds:
            error = (last_exec.get("stderr") or last_exec.get("status") or "")[:4000]
            revised = revise_code(
                generated["task"], code, error, language=lang, llm_call=llm_call, model=model
            )
            if not revised:
                break
            code = revised

    return {
        "status": "failed",
        "language": lang,
        "task": generated["task"],
        "code": code,
        "attempts": len(rounds),
        "rounds": rounds,
        "execution": last_exec,
    }


# --- Review-Schicht (zweite Meinung, anderes Modell) ----------------------

_REVIEW_SYSTEM_PROMPT = (
    "Du bist ein strenger Code-Reviewer. Bewerte den Code gegen die Aufgabe. "
    'Antworte NUR als JSON-Objekt: {"verdict": "ok" oder "issues", '
    '"issues": [kurze Strings]}. Kein Text davor oder danach.'
)


def _parse_review(raw: str) -> dict:
    """Liest das Reviewer-Urteil tolerant (JSON bevorzugt, sonst Heuristik)."""
    text = (raw or "").strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group(0))
            verdict = str(data.get("verdict", "")).lower().strip()
            issues = data.get("issues") or []
            if not isinstance(issues, list):
                issues = [str(issues)]
            issues = [str(i) for i in issues if str(i).strip()]
            if verdict not in {"ok", "issues"}:
                verdict = "issues" if issues else "unknown"
            return {"verdict": verdict, "issues": issues}
        except (ValueError, TypeError):
            pass
    low = text.lower()
    if low and "ok" in low and "issue" not in low and "fehler" not in low:
        return {"verdict": "ok", "issues": []}
    return {"verdict": "unknown", "issues": []}


def review_code(
    task: str,
    code: str,
    language: str = DEFAULT_LANGUAGE,
    llm_call=None,
    model: str | None = None,
) -> dict:
    """Zweite Meinung: ein Critic-Pass, per Routing auf einem ANDEREN Modell.

    Der Pruefer soll nicht der Autor sein, darum ``model_for("review")`` als
    Standard. Rueckgabe: ``{status, verdict, issues, model, raw}`` mit
    ``verdict`` aus ``ok`` / ``issues`` / ``unknown``.
    """
    if not isinstance(code, str) or not code.strip():
        raise ValueError("code darf nicht leer sein")
    caller = llm_call or _default_llm_call
    chosen = model or model_for("review")
    prompt = (
        f"Sprache: {language}\nAufgabe: {task}\n\nCode:\n{code}\n\n"
        "Bewerte knapp: Ist der Code korrekt und erfuellt er die Aufgabe?"
    )
    raw = caller(prompt, chosen, _REVIEW_SYSTEM_PROMPT)
    parsed = _parse_review(raw)
    return {
        "status": "ok",
        "verdict": parsed["verdict"],
        "issues": parsed["issues"],
        "model": chosen,
        "raw": raw,
    }
