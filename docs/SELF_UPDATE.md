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

## Harte Grenzen

- Keine geheimen Werte in Repo oder Commit.
- Keine kostenpflichtigen Anbieter oder APIs.
- Keine öffentlichen Gateway-Ports.
- Kein Auto-Merge.
- Kein Auto-Deploy.
- Kein Update ohne Backup und gruenes CI.
- Kein blindes Download/Install/Execute aus dem Netz.
