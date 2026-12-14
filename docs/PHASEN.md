# Phasen-Fahrplan

**Phase 0 – Prüfen & Entscheiden — ERLEDIGT: GO für OpenClaw**
- Windows via WSL2 (Node 24). Kein lokales Modell nötig; freie Cloud per Key; Ollama optional.
- Skills = Ordner mit SKILL.md. Discord unterstützt. Gateway auf 127.0.0.1:18789, nicht öffentlich. Lizenz MIT.
- Bedingungen: WSL2 einrichten; Fernzugriff per Tailscale statt Portfreigabe.

**Phase 1 – Fundament stabil**
1. WSL2 + Node 24 prüfen/installieren.
2. `npm install -g openclaw@latest`, dann `openclaw onboard --install-daemon`.
3. Konfig (siehe `config/openclaw.example.json`); Anbieter-Key via `.env`.
4. Discord-Bot-Token eintragen, Kanal einhängen.
5. Ziel: „Hallo" in Discord → Antwort über Gemini.

**Phase 2 – Neutraler Motor**
- `docker compose up -d` (LiteLLM + n8n). OpenClaw auf LiteLLM zeigen lassen (`http://localhost:4000`).
- Ziel: Anbieter wechselbar ohne Code-Änderung; Ollama optional zuschaltbar.

**Phase 3 – StudyPilot als Modul**
- Bestehende StudyPilot-Logik in `skills/studypilot/` einhängen (Zitatprüfung, Orientierungsmodus).
- Ziel: „Fasse Kapitel X mit Belegen zusammen" läuft über OpenClaw.

**Phase 4 – Automatisierung**
- n8n-Workflow: ILIAS (offiziell/eigener Login) → neue Dateien → Lernzettel (1 A4) → Anki (AnkiConnect).
- ERM-Sperre als Dateifilter. Ziel: ein kompletter Wochen-Lauf, geprüft.

**Phase 5 – Claude als CEO/Connector**
- Claude (Pro) als Connector andocken: prüft/leitet, baut Skills mit; Bestätigungs-Gate für Unumkehrbares.
