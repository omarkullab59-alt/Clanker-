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
- `docker compose up -d` (LiteLLM + n8n), beide nur an `127.0.0.1` gebunden. Schlüssel in `.env`.
- OpenClaw auf `http://localhost:4000/v1` zeigen lassen; Primary-Modell `litellm/gemini-free`,
  API-Key als Env-SecretRef `LITELLM_MASTER_KEY`.
- LiteLLM-Fallbacks sind in `config/litellm.config.yaml` definiert. Modellnamen `groq-free` und
  optional `openrouter-free` erlauben den Anbieterwechsel ohne Code-Änderung.
- Ziel: echte Antwort über LiteLLM und getesteter Anbieterwechsel; Ollama optional zuschaltbar.

**Phase 3 – Erstes Modul einhängen**
- Ein Modul als OpenClaw-Skill unter `skills/` einhängen. Private/persönliche Module liegen in einem eigenen,
  privaten Repo und werden lokal eingehängt (siehe `docs/MODULE.md`), nicht in den öffentlichen Kern.
- Ziel: eine Modul-Aufgabe läuft sauber über OpenClaw.

**Phase 4 – Automatisierung (universell)**
- n8n-Workflows für wiederkehrende Abläufe bauen. Modul-spezifische (besonders private) Workflows gehören zum
  jeweiligen Modul in dessen eigenem Repo, nicht in den Kern.
- Ziel: ein Workflow manuell ausgelöst, Ergebnis geprüft.

**Phase 5 – Claude als CEO/Connector**
- Claude (Pro) als Connector andocken: prüft/leitet, baut Skills mit; Bestätigungs-Gate für Unumkehrbares.
