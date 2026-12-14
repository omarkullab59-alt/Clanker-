# Phasen-Fahrplan

**Phase 0 – Prüfen & Entscheiden — ERLEDIGT: GO für OpenClaw**
- Windows via WSL2 (Node 24). Kein lokales Modell nötig; freie Cloud per Key; Ollama optional.
- Skills = Ordner mit SKILL.md. Messenger (z. B. Discord) unterstützt. Gateway auf 127.0.0.1:18789, nicht öffentlich.
  Lizenz MIT.
- Bedingungen: WSL2 einrichten; Fernzugriff per Tailscale statt Portfreigabe.

**Phase 1 – Kern-Fundament stabil**
1. WSL2 + Node 24 prüfen/installieren.
2. `npm install -g openclaw@latest`, dann `openclaw onboard --install-daemon`.
3. Konfig (siehe `config/openclaw.example.json`); Anbieter-Key via `.env`.
4. Ohne Messenger laufen lassen: OpenClaws eingebaute Web-Chat-Oberfläche an Loopback (127.0.0.1) nutzen.
5. Ziel: „Hallo" im lokalen Web-Chat → Antwort über einen freien Anbieter (zuerst Gemini direkt).
6. Telegram oder Discord erst nach Phase 2 und ausdrücklicher Freigabe einhängen.

**Phase 2 – Neutraler Motor**
- `docker compose up -d` (LiteLLM + n8n). OpenClaw auf LiteLLM zeigen lassen (`http://localhost:4000`).
- Ziel: Anbieter wechselbar ohne Code-Änderung; Ollama optional zuschaltbar.

**Phase 3 – Erstes Modul einhängen (StudyPilot)**
- StudyPilot als OpenClaw-Skill in `skills/studypilot/` einhängen. Fachliche Funktionen/Regeln siehe `docs/MODULE.md`.
- Ziel: eine Modul-Aufgabe läuft sauber über OpenClaw (inkl. der Modul-Regeln, z. B. Zitatprüfung).

**Phase 4 – Automatisierung (universell)**
- n8n-Workflows für wiederkehrende Abläufe bauen. Modul-spezifische Workflows (z. B. StudyPilots ILIAS-Ablauf)
  gehören zum jeweiligen Modul, nicht zum Kern.
- Ziel: ein Workflow manuell ausgelöst, Ergebnis geprüft.

**Phase 5 – Claude als CEO/Connector**
- Claude (Pro) als Connector andocken: prüft/leitet, baut Skills mit; Bestätigungs-Gate für Unumkehrbares.
