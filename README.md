# Clanker

Clanker ist ein **Integrations-/Steuerungs-System**, das bestehende Open-Source-KI-Werkzeuge zu einem Ganzen
verbindet. Es ist das Dach über den einzelnen KIs und Werkzeugen. **StudyPilot** (KI-Lernassistent) ist das erste Modul.

> Dieses Repo enthält **eigenen** Code (Verbindungen, Skills, Workflows, Konfig-Vorlagen, Doku).
> Die externen Werkzeuge werden **referenziert/installiert**, nicht hineinkopiert. Siehe `ATTRIBUTION.md`.

## Architektur (Schichten)
| Schicht | Werkzeug | Rolle |
|---|---|---|
| Agent-Fundament | **OpenClaw** (MIT) | Hülle/Agent, lebt in Messengern (Discord in der Testphase), Skill-System |
| Anbieter-Router | **LiteLLM** (MIT) | Eine neutrale Schnittstelle über viele KI-Anbieter (frei + lokal) |
| Lokale Modelle | **Ollama** (optional) | Lokales Modell auf eigener Hardware – optional, nie Pflicht |
| Erstes Modul | **StudyPilot** | Lernassistent + Zitatprüfung + Orientierungsmodus (als OpenClaw-Skill) |
| Automatisierung | **n8n** (fair-code) | Workflows (z. B. Wochen-Lauf ILIAS → Lernzettel → Anki) |
| CEO/Qualität | **Claude (Pro)** | Prüft/leitet, baut Skills mit – macht Aufgaben nicht selbst |
| Später | Ultron, Whisper, FSRS | Geteiltes Gedächtnis (Lerngruppe), Sprache, Wiederholung |

OpenClaw ist der **eine** Motor. OpenJarvis (Apache-2.0) bleibt Rückfall. Ultron ist eine Schicht für später.

## Harte Regeln
- Keine KI-Kosten, keine kostenpflichtigen APIs/Fallbacks. Standard = kostenlose Cloud-KI.
- Lokale Modelle nur als optionaler Zusatz, nie Hauptmotor.
- Nur offizielle/quelloffene Wege. Kein Login-Scraping, keine fremden Cookies.
- Schlüssel ausschließlich in `.env` (siehe `.env.example`). `.env` wird nie committet.
- Zitatprüfung bleibt Pflicht. Lizenzen beachten und Urheber nennen (`ATTRIBUTION.md`).
- **ERM-Sperre:** Das ERM-Skript / „Introduction to Political Methodology“ (Prof. Shikano) nie in eine KI geben.
- **Keine Quiz-/Bonus-Automatik:** nur auf das Quiz vorbereiten, es nie selbst beantworten/übermitteln.

## Aufbau (Kurz)
1. `cp .env.example .env` und Schlüssel eintragen (Gemini usw.).
2. `docker compose up -d` startet n8n + LiteLLM.
3. OpenClaw separat unter WSL2 aufsetzen (siehe `docs/PHASEN.md`, Phase 1).
4. Fortschritt in `docs/FORTSCHRITT.md` pflegen.

## Ordnerstruktur
```
clanker/
├─ docs/         # Masterplan-Kurzfassung, Phasen, Fortschritt
├─ skills/       # eigene OpenClaw-Skills (studypilot/)
├─ workflows/    # n8n-Workflows als .json
├─ config/       # Konfig-Vorlagen (LiteLLM, OpenClaw)
└─ .github/      # CI (testet automatisch bei jedem Push)
```

## Status
Phase 0 (Prüfung) abgeschlossen: GO für OpenClaw. Nächster Schritt: Phase 1 (WSL2 + OpenClaw + Discord-Test).
