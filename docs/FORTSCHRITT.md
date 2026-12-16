# Fortschritt

Fortlaufendes Protokoll (nur Kern). Jeder Eintrag: Datum – was getan – was als Nächstes.
Beim Pausieren immer eine Zeile „WEITER HIER: …" setzen. Privates/Modul-Spezifisches gehört nicht hierher.

## Papersuche arXiv + OpenAlex – 2026-12-16
- 16:42 – Offizielle arXiv-Atom- und OpenAlex-Works-Suche mit injizierbarem Opener, DOI-/Titel-Deduplizierung und
  Quell-Links ergänzt; Cockpit-Endpunkt `/api/papers` validiert Suchanfragen und meldet Quellenfehler mit HTTP 503.
- 17:06 – Suchfunktionen auf klare Ergebnisfelder (bis zu drei Autor:innen, Abstract/Publikationsdatum/Verlag)
  abgestimmt; Cockpit zeigt Paper-Ergebnisse samt anklickbaren Quell-Links.
- Offline-Tests decken XML/JSON-Parsing, gekürzte Abstracts, leere und fehlerhafte Antworten, Deduplizierung sowie
  HTTP-Validierungs-/503-Pfade ab. Gesamtsuite: 240 bestanden; Ruff erfolgreich.
- PR #34 gegen `main` erweitert.
- WEITER HIER: CI und Review prüfen; nicht mergen oder deployen.

## Generische n8n-Automationen – 2026-12-16
- 13:45 – Manuellen Cockpit-Smoke-Test, neutrales Dokument→Karteikarten-Workflow-Gerüst mit Schedule-Trigger sowie
  wöchentliches Beispiel an `/api/upload` angebunden; alle Workflows bleiben inaktiv und credential-frei.
- Workflow-Guard prüft sämtliche `workflows/*.json` auf valides JSON, Trigger, Verbindungsziele und private/
  Credential-Muster. `docs/N8N.md` beschreibt Import, Ausführung, private Overlays und die Loopback-Grenze:
  n8n im Standard-Docker-Bridge-Netz kann den Host-Cockpit-Loopback nicht erreichen.
- 13:48 – Gesamte Testsuite: 197 bestanden; `ruff check .`, JSON-Parsing und `git diff --check` erfolgreich.
- PR #27 gegen `main` eröffnet; keine Aktivierung, öffentliche Bindung oder Deploy-Aktion.
- WEITER HIER: CI und Review prüfen; nicht mergen oder deployen.

## V1.0-C – Robustheit & Sicherheit – 2026-12-15
- 15:06 – `/api/upload` akzeptiert serverseitig nur PDF/TXT/Markdown bis 15 MiB und
  weist falsche Endungen, Base64 und Größen vor Extraktion zurück. `/api/web` prüft
  Query-Typ, Leerwert und Länge; alle HTTP-Fehler liefern `status` und `message`.
- LLM-/Web-Aufrufe haben endliche Timeouts und maximal einen Retry bei transienten
  Fehlern; Cockpit-Client-Reads haben ebenfalls ein Zeitlimit. Fehlerlogs enthalten
  nur Endpoint und Fehlertyp, keine Schlüssel, Dokumente oder Suchanfragen.
- Dokument- und Suchinhalte werden als JSON-Daten übergeben und per System-Prompt
  ausdrücklich als nicht vertrauenswürdige Quellen markiert. `SECURITY.md` bestätigt
  Loopback-only (`127.0.0.1`) sowie diese Datenbehandlung. Der benannte Masterprompt
  war im Repository nicht vorhanden; umgesetzt wurden die expliziten Aufgaben und
  die vorhandenen Repository-/Sicherheitsregeln.
- 15:07 – Gezielte Cockpit-/StudyPilot-Tests: 44 bestanden; Ruff und `git diff --check`
  sauber. Gesamtsuite: 142 bestanden, 11 Fehler durch fehlendes WSL-`/bin/bash` bzw.
  Windows-Portprüfung.
- WEITER HIER: Feature-Branch als PR gegen `main` öffnen; nicht mergen oder deployen.

## Phase 4 – StudyPilot-Semantische Suche / RAG – 2026-12-15
- 14:36 – Optionale lokale (`sentence-transformers`) und Gemini-Free-Embedding-Anbieter über
  `EMBEDDINGS=local|gemini` ergänzt; Gemini nutzt den vorhandenen LiteLLM-Key und einen eigenen
  Embedding-Alias. SQLite speichert Chunk-Vektoren lokal und erhält Dokument-/Seitenbezüge.
- Semantische und hybride Suche sind optional; FTS5 bleibt Standard und wird bei nicht verfügbarem
  Provider mit klarer Meldung als Rückfall genutzt. Keine echten Dokumente oder Modellaufrufe in Tests.
- 14:43 – 52 StudyPilot-Tests und repository-weites Ruff bestanden; 126 weitere Tests bestanden,
  wenn Windows-inkompatible Shell-/Portprüfungen ausgeschlossen werden. Gesamtlauf: 129 bestanden,
  11 Umgebungsfehler (WSL-Bash-RPC und Windows-Porttest).
- WEITER HIER: Offenen PR und CI prüfen; nicht mergen oder deployen.

## Phase 3 – StudyPilot-Bibliothek und Volltextsuche – 2026-12-15
- 14:17 – Lokale SQLite-Bibliothek mit Dokumentmetadaten, vollständiger Analyse, Schlagwörtern/Themen,
  seitenbezogenen Text-Chunks und Analysehistorie ergänzt; gleiche Dokument-ID aktualisiert den Eintrag.
- FTS5 durchsucht Titel, Autor:innen, Themen und Seiteninhalt; Treffer enthalten Dokument-ID und Seite.
  Speicherung erfolgt nur nach expliziter Pipeline-Option; Datenbank liegt unter dem ignorierten `data/`.
- 14:17 – 46 StudyPilot-Unit-Tests erfolgreich; `ruff check .` sauber; keine echten Dokumentdaten verwendet.
- WEITER HIER: PR #13 gegen `main` prüfen; nicht mergen oder deployen.

## Phase 1 – Generische Dokumentverarbeitung – 2026-12-15
- PDF-Text-/Scan-Erkennung mit OCRmyPDF-Fallback, plus DOCX, Markdown, TXT und Bild-OCR über lazy optionale Backends ergänzt.
- Seitenbezüge, DOCX-Überschriften/-Tabellen/-Fußnoten und abschnittsweises Chunking ergänzt; unsichere/unerkennbare Inhalte werden markiert, nicht rekonstruiert.
- Optionale Pakete nur in `requirements-optional.txt` dokumentiert; keine Backends installiert oder Dateien außerhalb des Repos verarbeitet.
- 13:53 – 39 Dokument-/Pipeline-/Cockpit-Tests bestanden und Ruff sauber. Gesamtsuite: 112 bestanden, 11 Fehler
  durch Bash/WSL-RPC und Portprüfung in dieser Windows-Umgebung.
- WEITER HIER: Feature-Branch `feat/phase1-dokumentenverarbeitung` als PR gegen `main` öffnen; keine Merge-/Deploy-Aktion.

## Phase 2 – Quellengestützte Literatur-Analyse – 2026-12-15
- Abschnittsweise JSON-Analyse mit festen zwölf Abschnitten, Zusammenführung, Markdown-Ausgabe und Prüfung von Zitaten, Seitenzahlen und Literaturbelegen ergänzt.
- Optionale Integration über die bestehende LiteLLM-Anbindung auf `gemini-free`/`groq-free`; Zusammenfassung und Karteikarten bleiben unabhängig nutzbar.
- 14:10 – 30 gezielte Analyse-/Pipeline-/Cockpit-Tests bestanden, Ruff sauber. Gesamtsuite: 119 bestanden, 11 Fehler durch Bash/WSL-RPC und Portprüfung in dieser Windows-Umgebung.
- WEITER HIER: PR gegen `main` prüfen; nicht mergen oder deployen.

## Phase 7 – Kontrolliertes Selbst-Update – 2026-12-14
- 20:17 – Branch direkt von `origin/main` vorbereitet; keine Live-Dienste oder Netzaktionen ausgeführt.
- Dependabot für wöchentliche GitHub-Actions-Updates mit begrenzter PR-Anzahl ergänzt.
- Offline-Modell-Watch ergänzt: lokale JSON-Fixture wird geprüft, freie Kandidaten werden nur als Vorschlag ausgegeben;
  keine Provider-Abfrage und keine Config-Aenderung.
- Update-Guard ergänzt: nur `main`, grünes CI, Backup und ausdrückliche Freigabe erlauben einen manuellen Update-Lauf;
  das Skript führt weder `git pull`, Installation, Docker noch Deploy aus.
- Fremde Skills bleiben gesperrt, bis Quelle, Lizenz und Sicherheit separat geprüft und bestätigt sind.
- 20:19 – Sieben Phase-7-Unit-Tests erfolgreich; Modell-Watch und Update-Guard bleiben offline und ändern nichts.
- WEITER HIER: Unit-Tests für Modellvorschlag und Update-Gates ausführen, Änderungen als PR gegen `main` öffnen.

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
- Offen: Dauer-Hosting entscheiden (WSL2-PC oder kleiner Server).

## Phase 2 – 2026-12-14
- 13:12 – Aktuellen Remote-Stand als Basis verwendet; parallele Remote-Historie nicht überschrieben.
- 13:12 – LiteLLM und n8n laufen lokal auf `127.0.0.1:4000` bzw. `127.0.0.1:5678`.
- 13:12 – LiteLLM `/v1/models` liefert `gemini-free`, `groq-free` und `openrouter-free`; Gemini- und Groq-Variablen sind im LiteLLM-Container gesetzt.
- 13:12 – Completion-Aufrufe scheitern mit `Temporary failure in name resolution` für `generativelanguage.googleapis.com` und `api.groq.com`. Auch `curl -I https://generativelanguage.googleapis.com` scheitert mit `Could not resolve host`.
- 13:12 – LiteLLM versucht den konfigurierten Fallback (Gemini→Groq und Groq→Gemini); beide Provider-Aufrufe scheitern am selben DNS-Fehler. OpenRouter wurde mangels optionalem Key nicht getestet.
- 13:12 – OpenClaw-Konfiguration validiert: Base URL `http://localhost:4000/v1`, Env-SecretRef `LITELLM_MASTER_KEY`, Primary `litellm/gemini-free`, Fallback `litellm/groq-free`, Gateway `loopback:18789`.
- 13:12 – Gateway-Start erreicht nach langer State-/SQLite-Aktivierung den Lifecycle, endet anschließend mit `Killed` (Exit 137); HTTP-Server/Web-Chat lauscht nicht. Logs zeigen lange Agent-DB-Aktivierung und langsame SQLite-Transaktion; eine konkrete OOM-Ursache ließ sich aus verfügbaren cgroup-Daten nicht beweisen.
- Ergebnis: Container, Modellkatalog, LiteLLM-Fallback und OpenClaw-Konfiguration sind bereit. Live-Antworten und Web-Chat/Anbieterwechsel sind wegen Provider-DNS-Ausfall und beendetem Gateway nicht bestätigt.
- WEITER HIER: Codespace-Outbound-DNS beheben bzw. in einer Umgebung mit Provider-DNS fortsetzen; OpenClaw-State-/SQLite-Startverzögerung untersuchen, Gateway auf Loopback starten, danach Gemini- und Groq-Web-Chat-Antworten bestätigen.

## Offline-Codearbeiten – 2026-12-14
- KI-freie `text_to_cards`- und `cards_to_tsv`-Funktionen ergänzt; Duplikat- und UTF-8/Umlaut-Fälle getestet.
- Offline-Preflight ergänzt: .env-Namen ohne Werte, YAML, Compose-Konfiguration und Ports geprüft; bei Fehlern nur sichere Zusammenfassung ausgegeben.
- Makefile-Ziele für test/preflight/up/down/lint ergänzt und Ruff-CI-Job hinzugefügt.
- 29 Unit-Tests erfolgreich; `bash -n`, YAML-, JSON- und Diff-Prüfungen erfolgreich.
- Lokaler Preflight meldet erwartungsgemäß fehlendes `OPENROUTER_API_KEY` und belegte Ports 4000/5678; er hat keine Dienste gestartet.
- Ruff ist in dieser Offline-Umgebung nicht installiert; der CI-Job installiert Ruff vor dem Lint-Lauf.
- WEITER HIER: Im CI-Run Ruff-Ergebnis prüfen; für erfolgreiches lokales Preflight alle `.env.example`-Variablen setzen und Ports 4000/5678 freigeben.

## Lokales Gedächtnis – 2026-12-14
- Standardbibliotheks-Implementierung für Themenbaum, SQLite-Speicher und Hashing-/Kosinus-Suche ergänzt.
- Nur `memory/example/**` ist freigegeben; sonstige Gedächtnis-Inhalte bleiben lokal/privat ignoriert.
- Dokumentation zu lokalem Inhalt und späterem Graph-/Ultron-Ausbau ergänzt.
- WEITER HIER: Gedächtnis-Unit-Tests und Git-Ignore-Regeln prüfen.

## Optionale Dokument-Tools – 2026-12-14
- Offline-Stub für UTF-8-Text/Markdown und Hinweise für fehlende Docling-/Tesseract-Backends ergänzt.
- Optionale Pakete nur in `requirements-optional.txt` dokumentiert; Installer enthält ausschließlich auskommentierte manuelle Befehle.
- WEITER HIER: Dokument-Stub-Tests und Offline-/CI-Prüfungen ausführen.

## Offline-Erweiterung – 2026-12-14
- OpenClaw-Konfigurationsgenerator ergänzt. Er liest `.env`/Umgebung, schreibt eine Env-SecretRef statt des Key-Klartexts und verweigert ohne `--force` das Überschreiben.
- StudyPilot-Pipeline ergänzt: Schutzfilter vor Dokumentzugriff, offline austauschbarer Summarizer-Stub, Zitatstatus („unbestätigt“) und TSV-Karteikarten.
- Drei generische Prompt-Vorlagen, ein inaktives manuelles n8n-Workflow-Gerüst und ein Mermaid-Architekturdiagramm ergänzt.
- Backup/Restore für Workflows und lokalen Memory-Baum/SQLite ergänzt. Restore unterstützt `--dry-run`; ersetzende Aktionen erfordern `--force`. Backup-Ziele werden ignoriert.
- Bootstrap mit `--check`, Werkzeugprüfung, Preflight, Compose-Start und lokalen HTTP-Erreichbarkeitstests ergänzt. Bereits laufende Compose-Dienste werden bei der Portprüfung berücksichtigt.
- Keine Installation, kein Containerstart, kein Anbieter-Netz und keine echten Backup-/Restore-Aktionen wurden in dieser Offline-Arbeit ausgeführt.
- Auf dem Server später: `.env` sicher ausfüllen, `scripts/bootstrap.sh --check` ausführen und nach Prüfung bewusst `scripts/bootstrap.sh` starten. Für OpenClaw `LITELLM_MASTER_KEY` in die Gateway-Prozessumgebung exportieren; Konfigurationsdatei enthält nur eine Env-Referenz. Prompt-/Workflow-Vorlagen bei Bedarf manuell prüfen und importieren; Restore erst nach `--dry-run` mit `--force`.
- 55 Offline-Tests bestanden; `bash -n` und JSON-Validierung erfolgreich. Ruff ist lokal nicht installiert und wurde nicht nachinstalliert; CI muss den vorhandenen Ruff-Job noch bestätigen.
- WEITER HIER: CI-Ergebnis prüfen; Web-Chat-/Provider-Meilenstein bleibt wegen der bestehenden DNS-/Gateway-Blocker offen.

## Sichere Web-/Computer-Stubs – 2026-12-14
- Reine Offline-Stubs für `skills/web/` und `skills/computer/` vorbereitet. Web-Suchen und Seitenaufrufe validieren Eingaben, führen aber kein Netz aus.
- Der Computer-Stub erzeugt nur Trockenlauftexte, blockiert gefährliche Befehlsmuster und unterstützt optional eine Erlaubnisliste.
- `SECURITY.md` dokumentiert Bestätigungs-Gate, least privilege, Isolation, Nutzungsbedingungen, Cookie-/Login-Verbote und Secret-Behandlung.
- Browser Use und Open Interpreter stehen nur als kommentierte optionalen Abhängigkeiten in `requirements-optional.txt` und `scripts/install.sh`.
- WEITER HIER: Unit-Tests ausführen; echte Agenten, Netzzugriffe und Installationen bleiben gesperrt.

## Live-Deployment auf Dauer-Host – 2026-12-14 (Phase 1 + 2 ABGESCHLOSSEN)
- Hosting-Entscheidung getroffen: card-freier Dauer-Host (Azure for Students, Ubuntu 24.04) für ~3 Wochen; danach Migration auf eigenen PC (WSL2) geplant. Auto-Shutdown aus (24/7).
- Repo auf dem Host geklont, `scripts/install.sh` ausgeführt (Docker, Node 24, Tailscale). Tailscale verbunden → privater Fernzugriff ohne offene Ports.
- `.env` auf dem Host befüllt (git-ignoriert, nie committet). `scripts/bootstrap.sh` gestartet: LiteLLM (:4000) + n8n (:5678) laufen.
- **Der im Codespace blockierende Provider-DNS-Ausfall besteht auf dem Dauer-Host NICHT** – ausgehende Verbindungen zu Gemini/Groq funktionieren.
- Veraltete Modellnamen auf echte Provider-IDs korrigiert: `gemini/gemini-flash-latest` und `groq/openai/gpt-oss-20b`. (OpenRouter-ID noch offen.)
- **Meilenstein Phase 2 erreicht:** LiteLLM liefert echte Antwort von Gemini („Hallo!") über `/v1/chat/completions`; Anbieterwechsel per Config ohne Code-Änderung bestätigt.
- OpenClaw installiert und per `openclaw configure` eingerichtet (Primary `litellm/gemini-free`, Fallback `litellm/groq-free`).
- OpenClaw als **systemd-Dienst mit Lingering** installiert → läuft dauerhaft, neustart- und abmeldefest. Gateway bleibt auf `127.0.0.1:18789` (nicht öffentlich).
- **Meilenstein Phase 1 erreicht:** Health check grün (Gateway antwortet, Agent `clanker` default). Oberfläche privat über `tailscale serve` im eigenen Tailnet erreichbar (HTTPS, nur eigene Geräte, kein Funnel/öffentlich) → vom iPad/Browser nutzbar.
- WEITER HIER: Phasen 3–7 als Repo-Code aufbauen (Beispiel-Modul-Skill, n8n-Workflows, Claude-CEO/Connector, Interface/Cockpit+Stimme, kontrolliertes Selbst-Update). Deploy-Schleife: Code im Repo → push → auf dem Host `git pull && scripts/bootstrap.sh`. Offen/klein: OpenRouter-Modell-ID fixen; Modellnamen-Fix in Repo zurückspielen; n8n-Erreichbarkeit prüfen; LICENSE-Name eintragen.

## Phase 3 – StudyPilot – 2026-12-14
- 18:55 – Beispiel-Modul `skills/studypilot/` vervollständigt: `SKILL.md` beschreibt Funktionen, Befehle,
  Schutzfilter, Zitatstatus, Offline-Betrieb und das Verbot bewerteter Automatik.
- 18:55 – Guard, Orientierung, Flashcards, Dokumentadapter und Pipeline als zusammenhängende lokale Offline-Schnittstelle
  ergänzt; die Pipeline unterstützt Schutzfilter, fehlende Dateien, Priorisierung und JSON-Ausgabe.
- 18:55 – Unit-Tests für Pipeline-Fehlerstatus und Abschnittspriorisierung sowie klaren Dokument-Fehlertext ergänzt.
- 19:06 – Alle 25 StudyPilot-Unit-Tests erfolgreich; Pipeline-Smoke-Test erfolgreich; vollständige Suite in dieser
  Windows-Umgebung teilweise durch defekte `bash`-/WSL-RPC-Auflösung blockiert, nicht durch StudyPilot-Änderungen.
- Nichts Privates oder Uni-Spezifisches wurde aufgenommen; alle Daten stammen aus `skills/studypilot/examples/`.
- WEITER HIER: Änderungen als PR auf den Feature-Branch öffnen und Phase 3 erst nach grünem CI als abgeschlossen melden.

## Phase 6 – Interface – 2026-12-14
- 20:01 – Branch direkt von `origin/main` vorbereitet; Cockpit-Prototyp bleibt anwendungsneutral und ohne private Daten.
- 20:01 – Lokaler Loopback-Server für `/api/status` und `/api/chat` ergänzt; HTTP-Antworten bleiben offline und
  sicherheitskritische Chat-Anfragen erhalten ein Freigabe-Gate.
- 20:01 – Sprach-Pipeline als ausführbarer Trockenlauf für openWakeWord → Whisper → LiteLLM → Piper/sherpa-onnx
  dokumentiert; kein Mikrofon, Lautsprecher, Anbieter-Netz oder Dienststart wird ausgeführt.
- 20:05 – Neun Interface-Unit-/HTTP-Tests erfolgreich; Cockpit ruft Status und Chat lokal vom Loopback-Dienst ab.
- Optional-Komponenten und deren Lizenz-/Prüfhinweise in `ATTRIBUTION.md` ergänzt.
- WEITER HIER: Unit- und HTTP-Smoke-Tests ausführen, Änderungen als PR gegen `main` öffnen und Live-Mikrofon-/Hosttests offen lassen.

## Phase 4 – n8n-Automatisierung – 2026-12-14
- 19:21 – Branch direkt von `origin/main` erstellt; Phase-3-Stand und parallele Historie nicht überschrieben.
- 19:21 – Generischen n8n-Smoketest erweitert: Manual Trigger → Ergebnis setzen → Zeitstempel und Log erzeugen.
- 19:21 – Import- und Ausführungsschritte in `workflows/README.md` dokumentiert; keine Credentials, keine externen
  Anbieter und keine Netzwerkaufrufe vorgesehen.
- Unit-Test ergänzt, dass der Smoke-Workflow offline bleibt und in der korrekten Reihenfolge verbunden ist.
- WEITER HIER: Workflow- und bestehende Tests ausführen, als PR gegen `main` öffnen und erst nach Prüfung abschließen.

## Phase 5 – Claude-CEO-/Connector – 2026-12-14
- 19:29 – Branch direkt von `origin/main` vorbereitet; ausschließlich neutrale Connector-/Review-Struktur vorgesehen.
- 19:29 – Offline-Blueprint für Rollen, Modul-Lauf und Bestätigungs-Gate ergänzt.
- 19:29 – Kein API-Client, keine Secrets und keine Ausführungs-/Netzwerkaktion eingebaut.
- 19:31 – Sechs Connector-Unit-Tests sowie der JSON-CLI-Smoke-Test erfolgreich; Syntaxprüfung erfolgreich.
- WEITER HIER: Änderungen als PR gegen `main` öffnen und Phase 5 erst nach Prüfung abschließen.

## Phase 6 – Analyse-Ansicht & Export – 2026-12-16
- Analyse-API für Uploads und gespeicherte Bibliotheksanalysen ergänzt; unvollständige Analysen und optionale Export-Abhängigkeiten melden Status und Nachricht statt Scheinerfolg.
- Cockpit-Bibliothek um Liste, Volltextsuche, Abruf und modellfreien Vergleich erweitert; Bibliotheks-Lesewege öffnen SQLite strikt im Read-only-Modus.
- Deterministische Markdown-Exporte und lazy DOCX/PDF-Exporte für die 12-teilige Analyse und Vergleichsmatrix ergänzt.
- TRIAD-Layout und bestehende Element-IDs beibehalten; Analysebereiche zeigen alle 12 Abschnitte, Prüfstatus, Lade-/Leer-/Fehlerzustände und Export-Buttons.
- Keine externen Dienste gestartet und keine optionalen Pakete installiert; Analyse-Tests mocken den Modellaufruf.
- 192 Tests bestanden; Python-Compile-, Inline-JavaScript-, vorhandene-ID- und Diff-Prüfungen erfolgreich. GitHub Actions für Python, Node und Ruff sind grün; Ruff war lokal nicht installiert.
- PR #26 gegen `main` geöffnet; kein Merge oder Deploy ausgeführt.
- WEITER HIER: PR-Review abwarten; Änderungen nur nach Review-Anforderungen ergänzen, weder Auto-Merge noch Deploy ausführen.
