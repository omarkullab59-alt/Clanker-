# Fortschritt

Fortlaufendes Protokoll (nur Kern). Jeder Eintrag: Datum – was getan – was als Nächstes.
Beim Pausieren immer eine Zeile „WEITER HIER: …" setzen. Privates/Modul-Spezifisches gehört nicht hierher.

## 2026-12-14
- Repo-Gerüst „clanker" angelegt (README, LICENSE, ATTRIBUTION, .gitignore, .env.example, docker-compose,
  config-Vorlagen, workflows, docs, CI).
- Phase 0 abgeschlossen: GO für OpenClaw.
- Node geprüft; OpenClaw global installiert.
- Docker Compose installiert; `.env` aus `.env.example` angelegt (git-ignoriert).
- LiteLLM gestartet; Model-Names `gemini-free`, `groq-free`, `openrouter-free` geladen und über `/models` sichtbar.
- n8n läuft auf Port 5678; LiteLLM auf Port 4000.
- Phase 1 auf lokalen Web-Chat (127.0.0.1) festgelegt; kein Messenger/Token nötig. Messenger erst später + Freigabe.
- Generischen n8n-Smoketest-Workflow als JSON exportiert.
- Kern universell gehalten: alles Private/Uni-Spezifische aus `main` entfernt (gehört in ein separates, privates Repo).
- Offen: Live-Antwort „Hallo" über OpenClaw Web-Chat mit einem freien Anbieter bestätigen.
- Offen: Dauer-Hosting entscheiden (WSL2-PC oder kleiner Server).
- WEITER HIER: Gateway-Prozess starten, „Hallo" im lokalen Web-Chat testen, danach Phase 2 (OpenClaw → LiteLLM).
