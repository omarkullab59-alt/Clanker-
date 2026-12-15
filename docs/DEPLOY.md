# Clanker aufsetzen & betreiben (V1.0)

So bringst du Clanker auf einem eigenen Host (z. B. Ubuntu-VM oder PC mit WSL2) nachvollziehbar zum Laufen.
Alles bleibt **lokal/privat**: keine offenen Ports, kostenlose Anbieter, Schlüssel nur in `.env`.

## 1. Voraussetzungen
- Ubuntu 22.04/24.04 oder WSL2, `git`, Python 3.11+, Docker + Docker Compose, Node 20+.
- `scripts/install.sh` installiert das auf Ubuntu (benötigt `sudo`, startet keine Dienste, legt keine Secrets an).
- Prüfen ohne Installieren: `scripts/bootstrap.sh --check`.

## 2. Repo & Konfiguration
```bash
git clone https://github.com/omarkullab59-alt/Clanker-.git clanker
cd clanker
cp .env.example .env            # .env bearbeiten (wird NIE committet)
```
Mindestens einen freien Schlüssel eintragen (`GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY` oder `NVIDIA_API_KEY`),
ein `LITELLM_MASTER_KEY` setzen (frei wählbar) und bei Bedarf `CLANKER_MODEL` (Default `groq-free`).
Optional: `BRAVE_API_KEY` für die Websuche, `EMBEDDINGS=local|gemini` für die semantische Suche.

## 3. Motor starten (LiteLLM + n8n)
```bash
docker compose up -d                      # LiteLLM :4000, n8n :5678
# Nach .env-Änderungen den Router neu laden:
docker compose up -d --force-recreate litellm
```
LiteLLM braucht ~30 s zum Hochfahren. Test: `curl -s http://127.0.0.1:4000/health` bzw. Modelle auflisten.

## 4. Cockpit starten
```bash
python3 scripts/cockpit_server.py --port 18790     # bindet NUR an 127.0.0.1
```
Dauerbetrieb als systemd-User-Dienst (startet beim Hochfahren automatisch):
```ini
# ~/.config/systemd/user/clanker-cockpit.service
[Unit]
Description=Clanker Cockpit
[Service]
EnvironmentFile=%h/clanker/.env
ExecStart=/usr/bin/python3 %h/clanker/scripts/cockpit_server.py --port 18790
Restart=on-failure
[Install]
WantedBy=default.target
```
```bash
systemctl --user daemon-reload
systemctl --user enable --now clanker-cockpit
loginctl enable-linger "$USER"            # laeuft auch ohne aktive Anmeldung weiter
```
Das Cockpit liest die HTML-Datei bei jedem Aufruf frisch: HTML-Änderungen brauchen nur `git pull`,
Python-Änderungen zusätzlich `systemctl --user restart clanker-cockpit`.

## 5. Privater Fernzugriff (Tailscale, kein offener Port)
```bash
tailscale serve --bg --https 8443 127.0.0.1:18790
```
Dann vom iPad/Handy im eigenen Tailnet erreichbar unter `https://<host>.<tailnet>.ts.net:8443`.
**Nie** `tailscale funnel` / öffentliche Ports verwenden.

## 6. Daten & Bibliothek
- Die StudyPilot-Bibliothek legt ihre SQLite-Datenbank **automatisch** unter `data/` an (FTS5-Volltextsuche +
  optionaler Vektorindex). `data/` ist in `.gitignore` – **nichts Privates landet im Repo**.
- Es ist keine manuelle Migration nötig; die Tabellen werden beim ersten Schreiben erstellt.
- Echte, persönliche Dokumente gehören auf den eigenen PC, **nicht** auf eine Cloud-VM.

## 7. Backup / Wiederherstellung
```bash
scripts/backup.sh [ziel]                  # sichert Konfiguration/Daten
scripts/restore.sh <backup> --dry-run     # zeigt nur an
scripts/restore.sh <backup> --force       # ersetzt wirklich
```

## 8. Logs & Fehlersuche
- Cockpit-Logs: `journalctl --user -u clanker-cockpit -f` (Logs sind redigiert – keine Schlüssel).
- `/api/status` zeigt den echten Zustand (Modell, Netz, Websuche, Kartenzahl).
- LiteLLM nach `.env`-Änderung immer mit `--force-recreate` neu starten (ein einfaches `restart` lädt `.env` nicht neu).

## 9. Updates (optional automatisch)
Nur der über PR + grüne CI geprüfte `main` wird ausgerollt – kein Auto-Merge, kein fremder Code:
```bash
# zieht main alle 2 Min und startet das Cockpit nur bei Änderungen neu
systemctl --user enable --now clanker-update.timer
```
Deaktivieren: `systemctl --user disable --now clanker-update.timer`.
