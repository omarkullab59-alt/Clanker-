# Kontrolliertes Selbst-Update (Phase 7)

Phase 7 ist ein Vorschlags- und Freigabeprozess. Sie fuehrt kein blindes Update aus.
Kein Auto-Merge, kein Auto-Deploy, kein Netz-Download und kein Selbst-Umschreiben des Kerns.

## Abhaengigkeits-Updates

`.github/dependabot.yml` aktiviert woechentliche GitHub-Actions-Updates mit maximal fünf offenen PRs.
Python-/Shell-Abhaengigkeiten werden erst nach Hinzufuegung eigener Ecosystem-Konfigurationen gewartet.
Jeder Vorschlag muss CI bestehen und nach Review manuell gemergt werden.

## Modell-Watch

`scripts/model_watch.py` erzeugt nur einen Offline-Vorschlag. Es liest keine Anbieterlisten,
setzt keine API-Keys voraus und aendert `config/litellm.config.yaml` nicht.

```bash
py -3 scripts/model_watch.py --discovered beispieldatei.json
```

Die Fixture-Datei muss eine JSON-Liste mit freien Modellnamen sein. Nur Namen ohne bezahlte Annahme und mit
`-free` oder `:free` werden vorgeschlagen. Ergebnis: PR-Vorschlag, keine Konfigurationsaenderung.

## Gated Update-Gate

`scripts/update_guard.py` prueft ausschliesslich Freigabebedingungen:

- Zielbranche ist `main`
- CI-Status ist `passed`
- Backup wurde erstellt
- ausdrueckliche `"confirmation": "approved"`
- keine unbekannten oder gefaehrlichen Aktionen

Aufruf:

```bash
printf '{"branch":"main","ci_status":"passed","backup_created":true,"confirmation":"approved","proposed_actions":["git_pull","bootstrap_check","backup_restore_ready"]}' |
  py -3 scripts/update_guard.py --stdin-json
```

Das Ergebnis `status: ready` ist nur eine Freigabe fuer einen manuellen Betreiberlauf.
Das Skript startet weder `git pull` noch `bootstrap.sh`, startet keine Dienste und oeffnet keine Ports.

## Neue Funktionen und Skills

Neue Skills werden als Entwurf geprueft:

1. PR mit Tests und Doku
2. Lizenz-/Quelloffenheitsprüfung
3. Sicherheits- und Secrets-Pruefung
4. CI gruen
5. ausdrueckliche Freigabe
6. Fremde Skills erst nach separater Freigabe aktivieren

## Kontrollierter Update-Anwender (`scripts/self_update.py`)

`update_guard.py` **entscheidet** nur, ob ein Update freigegeben ist.
`self_update.py` **wendet** es an – aber ausschließlich, wenn der Guard `ready`
meldet (Branch `main`, CI bestanden, Backup vorhanden, Freigabe `approved`, nur
sichere Aktionen). Von sich aus tut es nichts: ohne `--apply` gibt es nur die
Gate-Bewertung aus.

Ablauf bei Freigabe:
1. **Backup** (`scripts/backup.sh`)
2. **Fast-Forward** auf `origin/main` (`git merge --ff-only`; kein Merge-Commit, keine Rewrites)
3. **Preflight** (`scripts/bootstrap.sh --check`)
4. **Cockpit-Neustart** (`systemctl --user restart clanker-cockpit`)
5. **Health-Check** (`/api/status` muss wieder `200` + `ok` liefern)

Schlägt ein Schritt oder der Health-Check fehl, wird **automatisch** auf den
vorherigen Commit zurückgerollt (`git reset --hard` + Neustart) und der Stand
ist wie vorher. Aufruf (nur nach deiner Freigabe):
```
echo '{"branch":"main","ci_status":"passed","backup_created":true,"confirmation":"approved","proposed_actions":["git_pull"]}' \
  | python3 scripts/self_update.py --stdin-json --apply
```

## Harte Grenzen

- Keine geheimen Werte in Repo oder Commit.
- Keine kostenpflichtigen Anbieter oder APIs.
- Keine öffentlichen Gateway-Ports.
- Kein Auto-Merge.
- Kein Auto-Deploy.
- Kein Update ohne Backup und gruenes CI.
- Kein blindes Download/Install/Execute aus dem Netz.
