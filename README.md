# Clanker

Clanker ist ein **universelles Integrations-/Steuerungs-System**: ein Dach, das bestehende Open-Source-KI-Werkzeuge
zu einem Ganzen verbindet und beliebige **Module** aufnehmen kann. Der Kern ist bewusst allgemein gehalten – er weiß
nichts über ein einzelnes Anwendungsfeld. Fachliches steckt in den Modulen.

> Dieses Repo enthält **eigenen** Code (Verbindungen, Skills, Workflows, Konfig-Vorlagen, Doku).
> Die externen Werkzeuge werden **referenziert/installiert**, nicht hineinkopiert. Siehe `ATTRIBUTION.md`.

## Kern-Architektur (universell)
| Schicht | Werkzeug | Rolle |
|---|---|---|
| Agent-Fundament | **OpenClaw** (MIT) | Hülle/Agent, nimmt Aufgaben in natürlicher Sprache an, Skill-System, lebt in Messengern |
| Anbieter-Router | **LiteLLM** (MIT) | Eine neutrale Schnittstelle über viele KI-Anbieter (frei + lokal) |
| Lokale Modelle | **Ollama** (optional) | Lokales Modell auf eigener Hardware – optional, nie Pflicht |
| Automatisierung | **n8n** (fair-code) | Beliebige Abläufe/Workflows |
| CEO/Qualität | **Claude (Pro)** | Prüft/leitet, baut Skills mit – macht Aufgaben nicht selbst |
| Später | **Ultron** (geteiltes Gedächtnis/Skills), **Whisper** (Sprache) | Universelle Erweiterungen |

OpenClaw ist der **eine** Motor. OpenJarvis (Apache-2.0) bleibt Rückfall. Ultron ist eine Schicht für später.
Der Kern ist anwendungsneutral – jedes Fachgebiet kommt als eigenes Modul dazu.

```mermaid
flowchart TB
    Claude["Claude (CEO / Qualität)"] -. prüft & leitet .-> OpenClaw
    OpenClaw["OpenClaw<br/>Agent & Skills"] --> LiteLLM["LiteLLM<br/>Anbieter-Router"]
    LiteLLM --> Cloud["Freie Cloud-Anbieter"]
    LiteLLM -. optional .-> Ollama["Ollama<br/>lokale Modelle"]
    OpenClaw --> N8N["n8n<br/>Automatisierung"]
    OpenClaw --> Modules["Module<br/>StudyPilot, weitere Skills"]
    N8N --> Modules
```

## Module (auf dem Kern)
Fachliches kommt als Modul dazu (OpenClaw-Skill unter `skills/`). **Private oder persönliche Module** gehören in ein
eigenes, privates Repo und werden lokal eingehängt – **nicht** in dieses öffentliche Repo. Siehe `docs/MODULE.md`.

## Harte Regeln (Kern, universell)
- Keine KI-Kosten, keine kostenpflichtigen APIs/Fallbacks. Standard = kostenlose Cloud-KI.
- Lokale Modelle nur als optionaler Zusatz, nie Hauptmotor.
- Nur offizielle/quelloffene Wege. Kein Login-Scraping, keine fremden Cookies.
- Schlüssel ausschließlich in `.env` (siehe `.env.example`). `.env` wird nie committet.
- Handeln nur mit Bestätigung bei Unumkehrbarem/Sicherheitskritischem.
- Lizenzen beachten und Urheber nennen (`ATTRIBUTION.md`).

(Modul-spezifische Regeln – z. B. Zitatprüfung, Datei-Sperren – stehen beim jeweiligen Modul in `docs/MODULE.md`.)

## Aufbau (Kurz)
1. `cp .env.example .env` und Schlüssel eintragen.
2. `docker compose up -d` startet n8n + LiteLLM.
3. OpenClaw separat aufsetzen (siehe `docs/PHASEN.md`, Phase 1). Für den ersten Test den lokalen Web-Chat auf 127.0.0.1 nutzen; Messenger werden erst später freigeschaltet.
4. Fortschritt in `docs/FORTSCHRITT.md` pflegen.

Für ein Ubuntu-System kann `scripts/install.sh` git, Docker + Compose, Node 24 und Tailscale installieren,
ohne Dienste zu starten oder Secrets anzulegen. Das Skript benötigt `sudo`.
`make test`, `make lint` und `make preflight` führen lokale Prüfungen aus; Preflight startet keine Dienste
und prüft unter anderem Secrets nur auf Vorhandensein, niemals durch Ausgabe ihrer Werte.
Preflight benötigt Python 3, Ruby (YAML-Prüfung) und Docker Compose; `scripts/install.sh` installiert Python 3 und Ruby mit.
`scripts/bootstrap.sh --check` prüft Voraussetzungen, ohne zu installieren oder Dienste zu starten;
`scripts/bootstrap.sh` installiert fehlende Werkzeuge, prüft erneut und startet LiteLLM+n8n.
`scripts/openclaw_config.py` schreibt eine OpenClaw-Konfiguration mit Env-SecretRef; vor dem Gateway-Start
muss `LITELLM_MASTER_KEY` in dessen Prozessumgebung verfügbar sein.
`scripts/backup.sh [zielordner]` sichert Workflows und lokalen Gedächtnisbaum/SQLite-Dateien.
`scripts/restore.sh <backup> --dry-run` zeigt eine Wiederherstellung an; tatsächliches Ersetzen verlangt `--force`.

## Ordnerstruktur
```
clanker/
├─ docs/         # Masterplan-Kurzfassung, Phasen, Module, Fortschritt
├─ skills/       # eigene OpenClaw-Skills (je Modul ein Ordner)
├─ workflows/    # n8n-Workflows als .json
├─ config/       # Konfig-Vorlagen (LiteLLM, OpenClaw)
├─ external/     # Andock-Stellen für eigene Forks (OpenJarvis, Ultron) als Submodule
└─ .github/      # CI (testet automatisch bei jedem Push)
```

## Status
Phase 0 abgeschlossen. Phase 2 ist konfiguriert; Live-Provider- und Web-Chat-Tests sind noch offen
(Codespace-DNS-Auflösung zu Gemini/Groq sowie OpenClaw-Gateway-Startproblem). Siehe `docs/FORTSCHRITT.md`.
