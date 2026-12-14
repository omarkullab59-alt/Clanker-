# Fortschritt

Fortlaufendes Protokoll. Jeder Eintrag: Datum – was getan – was als Nächstes.
Beim Pausieren immer eine Zeile „WEITER HIER: …" setzen.

## 2026-12-14
- Repo-Gerüst „clanker" angelegt (README, LICENSE, ATTRIBUTION, .gitignore, .env.example, docker-compose,
  config-Vorlagen, StudyPilot-Skill-Gerüst, workflows, docs, CI).
- Phase 0 abgeschlossen: GO für OpenClaw.
- Node 26 geprüft (über Ziel Node 24).
- OpenClaw 2026.12.11 global installiert.
- Docker Compose v2.40.3 installiert und `.env` aus `.env.example` angelegt; `.env` ist von Git ignoriert.
- LiteLLM gestartet und Model-Names `gemini-free`, `groq-free`, `openrouter-free` geladen.
- n8n-Datenvolume wegen Wurzelbesitzer korrigiert.
- Auftrag angepasst: Phase 1 nutzt OpenClaws lokalen Web-Chat auf 127.0.0.1; kein Discord-/Telegram-Token nötig.
- Gemini-Key lokal hinterlegt und OpenClaw-Onboarding steht als nächster Schritt.
- 2026-12-14 12:05 – Web-Chat statt Discord festgelegt; Discord-/Telegram-Konfiguration aus der Vorlagen-Phase entfernt.
- 2026-12-14 12:07 – LiteLLM/n8n gestartet; n8n-Datenvolumen auf UID 1000 korrigiert.
- 2026-12-14 12:10 – OpenClaw 2026.12.11 mit Gemini-Key lokal für Loopback konfiguriert. Wegen fehlendem systemd wurde der Daemon übersprungen und ein manueller Gateway-Prozess vorbereitet.
- 2026-12-14 12:13 – Live-Test offen: Gateway/Gemini konnten wegen Codespace-Ressourcen und externem DNS-Ausfall nicht bis zur Antwort bestätigt werden.
- 2026-12-14 12:15 – LiteLLM mit Master-Key `/models` geprüft: `gemini-free`, `groq-free`, `openrouter-free` sichtbar.
- 2026-12-14 12:17 – n8n läuft auf Port 5678; LiteLLM läuft auf Port 4000.
- 2026-12-14 12:18 – StudyPilot-Guard mit ERM-Dateifilter und Zitatprüfung als Skript ergänzt; n8n-Smoketest-Workflow als JSON exportiert.
- 2026-12-14 12:20 – 4 Guard-Tests erfolgreich; Workflow-JSON syntaktisch validiert.
- Offen: Live-Antwort „Hallo" über OpenClaw Web-Chat mit Gemini bestätigen.
- Offen: Live-Altstand aus github.com/LukeV-V/StudyPilot nur nach Zugriffs-/Lizenzentscheidung einhängen.
- Offen: Telegram-/Discord-Anbindung bleibt gesperrt, bis ich sie ausdrücklich freigebe.
- Offen: Dauer-Hosting bleibt offene Entscheidung (WSL2-PC oder kleiner Server).
- WEITER HIER: Mit normalem externem DNS/OpenClaw-Ressourcen den Gateway-Prozess starten, `Hallo` im Web-Chat testen und danach Phase 2 auf OpenClaw→LiteLLM umstellen.
