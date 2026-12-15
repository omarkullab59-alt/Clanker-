# Phase 6 – Cockpit und Stimme

Das lokale Interface bindet ausschliesslich an Loopback. Web-Cockpit und Sprach-Pipeline
oeffnen keine öffentlichen Ports.

## 6a – Cockpit

Die bestehende, neutrale Designvorlage liegt unter `design/cockpit-prototype/index.html`.
Der Loopback-Server verwendet ausschliesslich die Python-Standardbibliothek:

```bash
py -3 scripts/cockpit_server.py --port 18790
```

Die Seite ist dann unter `http://127.0.0.1:18790/` erreichbar. Der Dienst bindet absichtlich nur an
`127.0.0.1`; andere Hosts werden abgelehnt.

API:

- `GET /api/status` liefert die vom Cockpit-Server bekannten Konfigurationswerte. Modell und Anbieter
  erscheinen nur, wenn ein LiteLLM-Key gesetzt ist. Ein Fallback wird vom Cockpit nicht ermittelt,
  die externe Netzverbindung wird nicht geprüft. Websuche zeigt die Key-Konfiguration; Datei-Upload
  zeigt die lokale Endpunkt-Verfügbarkeit und maximale Dateigröße.
- `POST /api/chat` erwartet `{"message":"..."}` und antwortet lokal.
- `status: ok` wird nur bei einer echten Antwort des konfigurierten LiteLLM-Dienstes geliefert.
- Ohne Modellkonfiguration oder bei nicht erreichbarem KI-Dienst meldet der Chat einen Fehler;
  es wird keine vorbereitete Antwort als echte Antwort ausgegeben.
- Lösch-/Deploy-/Merge-/öffentliche-Port-Anfragen liefern `needs_confirmation`; es erfolgt keine Ausführung.

Das Cockpit zeigt keinen Kontingentverbrauch, keine Aufgaben-Zähler und keine Gerätestatus an,
weil dafür keine Datenquelle angebunden ist. Eine konfigurierte Modellverbindung bedeutet nicht,
dass ihre Erreichbarkeit geprüft wurde; der Netzwerkstatus bleibt daher „nicht geprüft“.

## 6b – Sprach-Pipeline

Die vorgesehene, noch nicht installierte Kette ist:

```text
openWakeWord -> Whisper -> LiteLLM -> Piper
                     \-> sherpa-onnx optional
```

Der Blueprint kann keinen Mikrofon-, Lautsprecher- oder Anbieterzugriff ausführen:

```bash
py -3 scripts/voice_pipeline.py
```

Die Ausgabe ist ein `dry_run`-JSON mit Host-Only-Status. Mikrofon-/TTS-Tests bleiben dem Dauer-Host vorbehalten,
weil diese Hardware in der Entwicklungsumgebung nicht verfügbar ist.

## Sicherheits- und UI-Regeln

- Gateway und Cockpit nur auf Loopback bzw. privat über Tailscale.
- Keine öffentlichen Ports oder Funnel.
- Keine fremden Marken-/Design-Nachbildungen.
- Idle = Teal, Hört zu = Cyan, Arbeitet = Bernstein, Bestätigung = Rot, jeweils zusätzlich mit Text/Icon.
- Motion nur, wenn die reduzierte Bewegungsoption es erlaubt.
- Keine Geräte-/Desktopänderungen ohne Bestätigungs-Gate.
- Keine Secrets oder privaten Daten in Interface-Dateien, Logs oder Beispielen.
