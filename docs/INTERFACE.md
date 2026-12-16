# Phase 6 – Cockpit und Stimme

Phase 6 bereitet ein lokales Interface vor. Die Ausführung bleibt an OpenClaw gebunden.
Web-Cockpit und Sprach-Pipeline oeffnen keine öffentlichen Ports.

## 6a – Cockpit

Die bestehende, neutrale Designvorlage liegt unter `design/cockpit-prototype/index.html`.
Der Loopback-Server verwendet ausschliesslich die Python-Standardbibliothek:

```bash
py -3 scripts/cockpit_server.py --port 18790
```

Die Seite ist dann unter `http://127.0.0.1:18790/` erreichbar. Der Dienst bindet absichtlich nur an
`127.0.0.1`; andere Hosts werden abgelehnt.

API:

- `GET /api/status` liefert eine neutrale Statusübersicht.
- `POST /api/chat` erwartet `{"message":"..."}` und antwortet lokal.
- `POST /api/analyze` analysiert einen Upload (`filename`, `content_base64`) oder lädt
  die gespeicherte Analyse mit `document_id`; Ausgabe enthält die zwölf Abschnitte.
- `GET /api/library` listet gespeicherte Dokumente; `GET /api/library/search?q=...`
  sucht Metadaten und Volltext; `GET /api/library/<document_id>` ruft einen Eintrag ab.
- `POST /api/compare` erwartet optional `{"document_ids":["…","…"]}` und liefert
  die gespeicherte Vergleichsmatrix ohne Modellaufruf.
- `POST /api/export` erzeugt Analyse- oder Matrix-Downloads als Markdown, DOCX oder
  PDF. DOCX (`python-docx`) und PDF (`reportlab`) werden nur bei Bedarf importiert;
  fehlt ein Extra, meldet der Endpunkt `not_available`.
- Sichere Nachrichten liefern `status: ok`.
- Lösch-/Deploy-/Merge-/öffentliche-Port-Anfragen liefern `needs_confirmation`; es erfolgt keine Ausführung.

Das echte Dashboard darf in späteren Schritten Live-Daten von OpenClaw/LiteLLM lesen. Dafür sind Provider-/Gateway-
Tests und ein lokaler Reverse-Proxy nötig; der aktuelle Stand bleibt offline und ist keine Live-Anbindung.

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
