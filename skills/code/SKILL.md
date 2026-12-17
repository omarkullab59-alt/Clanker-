---
name: code
description: >
  Top-Level-Codegenerierung in vielen Sprachen plus abgesichertes Sandbox-Ausführen.
  Ausführen ist standardmäßig gesperrt (Gate); erzeugter Code läuft nur nach
  ausdrücklicher Bestätigung. Nutzt ausschließlich den kostenlosen LiteLLM-Router.
version: 0.1.0
---

# Code-Skill (Clanker)

Dieser Skill gibt Clanker eine ernsthafte Programmier-Fähigkeit: Code in mehreren
Sprachen erzeugen und – nur mit Bestätigung – in einer abgesicherten Sandbox ausführen.
Er ist bewusst konservativ gebaut und hält die Grundregeln aus `CLAUDE.md` ein.

## Funktionen
- **Sprach-Erkennung** (`detect_language`): rät aus der Aufgabe eine Sprache; Standard Python.
  Unterstützt sind aktuell Python, JavaScript (Node), Bash und C.
- **Codegenerierung** (`generate_code`, `solve`): über den **injizierbaren** `llm_call`.
  Ohne Injektion läuft es über den vorhandenen LiteLLM-Router mit `gemini-free` / `groq-free`
  – **keine kostenpflichtigen Anbieter**. Die Antwort wird auf den ersten Codeblock reduziert.
- **Statischer Sicherheits-Scanner** (`scan_code`): markiert Netz-, Prozess-, Dateisystem- und
  Rechte-Muster. `block`-Funde verhindern den Lauf; `warn`-Funde werden nur gemeldet.
- **Abgesichertes Ausführen** (`run_code`): eigenes Temp-Verzeichnis, CPU-Limit, Speicherlimit
  (`RLIMIT_AS`), kein Core-Dump, eigene Session (`setsid`), Wanduhr-Timeout, gekürzte Ausgabe,
  minimale Umgebung ohne Proxy-Variablen. Python läuft isoliert (`-I -B`).

## Selbst-Check und Routing
- **`check_code(code, language)`** prüft Syntax/Parsing **ohne Ausführen** (Python `compile()`,
  JS `node --check`, Bash `bash -n`, C `gcc -fsyntax-only`) – deterministisch, kein LLM, kein Gate.
  `ok` ist True/False oder None (Programm fehlt). Die Test-Schleife macht daraus Schicht 1: ein
  Syntaxfehler wird erkannt und ausgebessert, ohne den Sandbox-Lauf zu verbrauchen.
- **`model_for(phase)`** wählt je Phase (`plan`/`generate`/`revise`/`review`) ein Modell aus den
  Umgebungsvariablen `CLANKER_MODEL_PLAN|CODE|REVIEW`; ohne Wert bleibt der Router-Standard. So kann
  der Prüf-/Review-Schritt bewusst auf einem anderen Modell laufen als die Generierung.

## Review-Schicht (zweite Meinung)
- **`review_code(task, code, ...)`** lässt den Code von einem **anderen** Modell bewerten
  (`model_for("review")`) – der Prüfer ist nicht der Autor. Urteil tolerant geparst:
  `verdict` aus `ok`/`issues`/`unknown` plus Fundliste. `solve_with_tests(..., review=True)`
  hängt nach bestandenen Tests ein solches Urteil an.

## Repo-Map (Kontext für große Projekte)
- **`repomap.build_repo_map(root, query, ...)`** liefert einen gerankten Symbol-Index, damit der
  Agent nur relevante Dateien sieht (siehe `repomap.py`). Reines stdlib, liest nur.

## Gate (wichtig)
`run_code` und `solve` führen **nichts** aus, solange nicht `allow_run=True` gesetzt ist.
Ohne Bestätigung kommt `status="needs_confirmation"` samt Sicherheitsbericht zurück.
Das entspricht Regel 8 in `CLAUDE.md`: Unumkehrbares/Sicherheitskritisches nur mit Bestätigung.
Blockierende Funde laufen zusätzlich nur mit ausdrücklichem `override_block=True`.

## Ehrliche Grenzen
- Die Sandbox ist eine **Prozess-Sandbox mit Ressourcenlimits**, kein Kernel-Jail.
  Eine harte Netz-Isolation bräuchte Namespaces/`unshare` mit Rechten, die hier nicht
  vorausgesetzt werden. Netzzugriff wird darum statisch **blockiert** und zur Laufzeit nur
  best-effort gedämpft (Proxy-Variablen entfernt). Darum: nur vertrauenswürdigen bzw.
  gescannten Code ausführen.
- Ressourcenlimits (`resource`) gibt es nur auf POSIX. Auf Windows entfällt dieser Teil.
- Ausgeführt wird nur, wenn die nötigen Programme (`python3`, `node`, `bash`, `gcc`) vorhanden
  sind; sonst `status="unavailable"` mit der Liste der fehlenden Programme.

## Beispiel
```python
from skills.code.scripts import code_skill as cs

gen = cs.generate_code("Berechne die ersten 10 Fibonacci-Zahlen", language="python")
# Lauf bleibt gated, bis bewusst bestätigt:
cs.run_code(gen["code"], "python")                 # -> needs_confirmation
cs.run_code(gen["code"], "python", allow_run=True) # -> ok, mit stdout
```
