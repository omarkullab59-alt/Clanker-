# Clanker

**Dein eigener KI-Koordinator – lokal, offen und kostenlos.** Clanker ist ein universelles Dach, das bestehende
Open-Source-KI-Werkzeuge zu einem Ganzen verbindet: ein Agent, der Aufgaben in natürlicher Sprache annimmt, über
viele **kostenlose** KI-Anbieter spricht, Abläufe automatisiert und beliebige **Module** aufnimmt – gesteuert über
einen Chat, später über Stimme und ein eigenes Cockpit.

Der Kern ist bewusst **anwendungsneutral**: Er weiß nichts über ein einzelnes Fachgebiet. Alles Fachliche steckt in
Modulen. So bleibt derselbe Kern für Studium, Recherche, Automatisierung oder eigene Ideen nutzbar.

> Dieses Repo enthält **eigenen** Code (Verbindungen, Skills, Workflows, Konfig-Vorlagen, Doku).
> Externe Werkzeuge werden **referenziert/installiert**, nicht hineinkopiert. Siehe `ATTRIBUTION.md`.

## Was Clanker besonders macht
- 🆓 **Keine KI-Kosten.** Standard sind kostenlose Cloud-Anbieter (Gemini, Groq, OpenRouter, NVIDIA NIM) über einen
  Router mit automatischem Fallback. Kein Bezahlmodell, keine Kreditkarte nötig.
- 🏠 **Lokal zuerst.** Läuft auf deinem eigenen Host; privater Fernzugriff über Tailscale, nichts offen im Internet.
  Lokale Modelle (Ollama) optional als Zusatz, nie als Pflicht.
- 🧩 **Universeller Kern + Module.** Ein Fundament, beliebig viele Module. Privates bleibt in privaten Modulen.
- 🔒 **Sicher by default.** Schlüssel nur in `.env`, Bestätigungs-Gate für alles Unumkehrbare, keine fremden Cookies/Logins.
- 🔄 **Kontrolliertes Selbst-Update.** Neue Versionen/Modelle nur über: Vorschlag → Test (CI) → Freigabe → Deploy → Rollback.

## Kern-Architektur
| Schicht | Werkzeug | Rolle |
|---|---|---|
| Agent-Fundament | **OpenClaw** (MIT) | Agent-Hülle, Aufgaben in natürlicher Sprache, Skill-System, lebt im Web-Chat & Messengern |
| Anbieter-Router | **LiteLLM** (MIT) | Eine neutrale Schnittstelle über viele KI-Anbieter (frei + lokal), automatische Fallbacks |
| Lokale Modelle | **Ollama** (optional) | Lokales Modell auf eigener Hardware – optional, nie Pflicht |
| Automatisierung | **n8n** (fair-code) | Beliebige Abläufe/Workflows |
| CEO/Qualität | **Claude** | Prüft/leitet, baut Skills mit – macht Aufgaben nicht selbst |
| Später | **Ultron** (geteiltes Gedächtnis/Skills), **Whisper/Piper** (Stimme) | Universelle Erweiterungen |

OpenClaw ist der **eine** Motor. OpenJarvis (Apache-2.0) bleibt Rückfall. Ultron ist eine Schicht für später.

```mermaid
flowchart TB
    Claude["Claude (CEO / Qualität)"] -. prüft & leitet .-> OpenClaw
    OpenClaw["OpenClaw<br/>Agent & Skills"] --> LiteLLM["LiteLLM<br/>Anbieter-Router"]
    LiteLLM --> Cloud["Freie Cloud-Anbieter<br/>Gemini · Groq · OpenRouter · NVIDIA"]
    LiteLLM -. optional .-> Ollama["Ollama<br/>lokale Modelle"]
    OpenClaw --> N8N["n8n<br/>Automatisierung"]
    OpenClaw --> Modules["Module<br/>StudyPilot, weitere Skills"]
    N8N --> Modules
```

## Schnellstart
```bash
cp .env.example .env          # mindestens einen freien Schlüssel eintragen (.env wird nie committet)
docker compose up -d          # startet LiteLLM (:4000) + n8n (:5678)
# OpenClaw separat aufsetzen – siehe docs/PHASEN.md, Phase 1 (erst lokaler Web-Chat auf 127.0.0.1)
```
Für ein Ubuntu-System installiert `scripts/install.sh` git, Docker + Compose, Node 24 und Tailscale (ohne Dienste zu
starten oder Secrets anzulegen; benötigt `sudo`). `scripts/bootstrap.sh --check` prüft Voraussetzungen, ohne zu
installieren; `scripts/bootstrap.sh` installiert Fehlendes und startet LiteLLM+n8n.
`make test`, `make lint`, `make preflight` führen lokale Prüfungen aus (Preflight startet keine Dienste und gibt
niemals Secret-Werte aus). Backup/Restore: `scripts/backup.sh [ziel]`, `scripts/restore.sh <backup> --dry-run`
(Ersetzen erst mit `--force`).

Das **Cockpit** startest du mit `python3 scripts/cockpit_server.py --port 18790` (bindet nur an `127.0.0.1`);
für Dauerbetrieb (systemd), privaten Zugriff per Tailscale, Datenbank, Backups und optionales Auto-Update siehe
**`docs/DEPLOY.md`**.

## Oberfläche: Cockpit
Ein eigenes, redaktionelles Web-Cockpit (iPad-/Handy-tauglich) mit lebendigem Neuron-Kern, großem zentralem Chat,
Live-Status und Aktivitäts-Log. Es ist **funktional (V1.0)**: echter Chat über den freien Anbieter-Router,
Dokumenten-Upload → Zusammenfassung/Karteikarten, Internet-Suche (Brave, optional), Lernmodus und Anki-Export – mit
Freigabe-Gate für alles Unumkehrbare. Es zeigt **nur echte Werte** (keine simulierten Daten) und bindet ausschließlich
an `127.0.0.1`. Start & Betrieb: **`docs/DEPLOY.md`**. Datei unter `design/cockpit-prototype/index.html`.
Eigenes Design, bewusst **kein** Nachbau fremder Marken. Eine lokale Sprach-Pipeline (Weckwort → Whisper → LLM → Piper)
ist als nächster Ausbau vorgesehen.

## Module
Fachliches kommt als Modul (OpenClaw-Skill unter `skills/`). Als Vorlage dient das neutrale Beispiel
`skills/studypilot/` (nur Beispieldaten). **Private/persönliche Module** gehören in ein eigenes, privates Repo und
werden lokal eingehängt – **nicht** in dieses öffentliche Repo. Details: `docs/MODULE.md`.

## Harte Regeln (Kern, universell)
- Keine KI-Kosten, keine kostenpflichtigen APIs/Fallbacks. Standard = kostenlose Cloud-KI.
- Lokale Modelle nur als optionaler Zusatz, nie Hauptmotor.
- Nur offizielle/quelloffene Wege. Kein Login-Scraping, keine fremden Cookies.
- Schlüssel ausschließlich in `.env` (siehe `.env.example`); `.env` wird nie committet.
- Handeln nur mit Bestätigung bei Unumkehrbarem/Sicherheitskritischem; Gateway nur an `127.0.0.1`.
- Lizenzen beachten und Urheber nennen (`ATTRIBUTION.md`).

(Modul-spezifische Regeln – z. B. Zitatprüfung, Datei-Sperren, keine Quiz-/Benotungs-Automatik – stehen beim jeweiligen Modul.)

## Roadmap
| Phase | Inhalt | Status |
|---|---|---|
| 0 | Entscheidung Motor (OpenClaw) | ✅ |
| 1 | Kern-Fundament über Web-Chat | ✅ live auf Host |
| 2 | Neutraler Motor (LiteLLM, freie Anbieter, Fallback) | ✅ live auf Host |
| 3 | Erstes Modul (Beispiel-Skill) | ✅ |
| 4 | Automatisierung (n8n-Workflow) | ✅ |
| 5 | Claude als CEO/Connector | ✅ |
| 6 | Interface: Cockpit + Stimme | ✅ |
| 7 | Kontrolliertes Selbst-Update | ✅ Guard + Anwender mit Backup/Health-Check/Rollback (`docs/SELF_UPDATE.md`) |

Das **Cockpit** ist als nutzbare **V1.0** umgesetzt: echte Funktionen (Chat, Upload→Analyse/Karten, Websuche, Lernmodus,
Anki-Export), keine simulierten Daten, serverseitige Validierung und Freigabe-Gate. Aufsetzen & Betrieb: `docs/DEPLOY.md`.

Details & Protokoll: `docs/MASTERPLAN.md`, `docs/PHASEN.md`, `docs/FORTSCHRITT.md`.

## Ordnerstruktur
```
clanker/
├─ docs/         # Masterplan-Kurzfassung, Phasen, Module, Fortschritt
├─ skills/       # eigene OpenClaw-Skills (je Modul ein Ordner)
├─ workflows/    # n8n-Workflows als .json
├─ config/       # Konfig-Vorlagen (LiteLLM, OpenClaw)
├─ design/       # Cockpit-Prototyp (visuelle Vorlage)
├─ scripts/      # install / bootstrap / preflight / backup / restore
└─ .github/      # CI (testet & lintet automatisch bei jedem Push)
```

## Mitmachen
Clanker ist offen und freut sich über Sterne ⭐ und Beiträge. Alles läuft über Pull Requests mit grüner CI
(Tests + Lint), gemerged nach Review. Fang bei `docs/PHASEN.md` an. Lizenz: MIT (siehe `LICENSE`).
