---
name: studypilot
description: >
  Generisches StudyPilot-Beispiel für Offline-Dokumentverarbeitung und optionale,
  quellengestützte Literatur-Analyse. Verwendet ausschließlich generische Dateien unter examples/.
version: 0.2.0
---

# StudyPilot (Beispiel-Modul)

Dieses Modul zeigt generisch, wie ein Lern-Assistent als OpenClaw-Skill funktioniert. Es arbeitet mit den
**Beispiel-Dateien** unter `examples/`. **Keine privaten/persönlichen Daten hier** – echte Unterlagen und echte
Schutzmuster bleiben außerhalb des öffentlichen Repos.

## Funktionen
- Schutzfilter prüft Dateinamen vor dem Lesen.
- Der Dokumentadapter liest Markdown und UTF-8-Text; PDF, DOCX und Bild-OCR sind
  über manuell installierte optionale Backends verfügbar.
- Dokumentextraktion erhält bekannte Seitenbezüge, markiert Unsicherheiten und
  bietet abschnittsweises Chunking ohne Textrekonstruktion.
- Die Pipeline extrahiert Text, wendet einen austauschbaren Summarizer an und erstellt Karteikarten.
- Jede Zusammenfassung erhält einen Zitatstatus: `zitat_vorhanden` oder `unbestätigt`.
- Abschnitte können deterministisch nach Wichtigkeits-Hinweisen priorisiert werden.
- Die optionale Literatur-Analyse erzeugt zwölf fest geordnete Abschnitte als JSON und Markdown.
- Zitate, Seitenangaben und Literaturbelege werden mit dem extrahierten Quelltext abgeglichen;
  nicht bestätigte Stellen bleiben als `unsicher` markiert.
- Erfolgreiche Analysen können ausdrücklich in einer lokalen SQLite-Bibliothek unter `data/`
  gespeichert, aufgelistet, abgerufen und mit FTS5 durchsucht werden; Treffer enthalten Dokument-ID
  und extrahierte Seite. Die Datenbank ist git-ignoriert.
- Schlagwörter und Themen werden aus den optional vorhandenen Analysefeldern übernommen oder beim
  Speichern explizit übergeben. Optionale semantische/hybride Suche indexiert Chunks in derselben
  lokalen SQLite-Datenbank und liefert ebenfalls Dokument-ID und Seite. FTS5 bleibt Standard und
  Rückfall, wenn der gewählte Embedding-Anbieter nicht verfügbar ist.
- `EMBEDDINGS=local` nutzt optional `sentence-transformers` und cached das Modell in `data/`;
  `EMBEDDINGS=gemini` nutzt den Gemini-Free-Embedding-Alias über den bestehenden LiteLLM-Router.
  Im lokalen Modus bleiben Dokumenttexte auf dem PC (der Modell-Download liegt beim ersten Start
  ebenfalls unter `data/`); Gemini-Modus überträgt Chunks und Suchanfragen an Gemini über LiteLLM.
  Es gibt keinen kostenpflichtigen Anbieter und keine verpflichtende ML-Abhängigkeit.
- Die Analyse nutzt ausschließlich die vorhandene LiteLLM-Anbindung mit `gemini-free` oder
  `groq-free`; ohne Key bleibt die Offline-Pipeline verfügbar.

## Skript-Aufrufe

```bash
# Schutzfilter
python3 skills/studypilot/scripts/studypilot_guard.py protected-check \
  skills/studypilot/config/protected_patterns.example.txt \
  skills/studypilot/examples/sample_lecture.md

# Zitat prüfen
python3 skills/studypilot/scripts/studypilot_guard.py citation-check \
  "Beispielhafte Aussage (Hood 1991)."

# Gesamte Beispiel-Pipeline als JSON
python3 skills/studypilot/scripts/pipeline.py \
  skills/studypilot/examples/sample_lecture.md \
  --patterns skills/studypilot/config/protected_patterns.example.txt \
  --hints prüfung verwaltung

# Optionale quellengestützte Analyse (LiteLLM-Key muss bereits in der Umgebung liegen)
python3 skills/studypilot/scripts/pipeline.py \
  skills/studypilot/examples/sample_lecture.md \
  --full-analysis --analysis-model gemini-free

# Eine erfolgreiche Analyse zusätzlich lokal speichern (legt data/ erst dann an)
python3 skills/studypilot/scripts/pipeline.py \
  skills/studypilot/examples/sample_lecture.md \
  --full-analysis --store-analysis --document-id beispiel-1 \
  --keywords verwaltung --topics "Öffentliche Dienste"

# Bibliothek optional semantisch oder hybrid durchsuchen (FTS5 bleibt Standard)
python3 skills/studypilot/scripts/pipeline.py --search-library "öffentliche Dienste" \
  --search-mode semantic
python3 skills/studypilot/scripts/pipeline.py --search-library "öffentliche Dienste" \
  --search-mode hybrid

# Karteikarten aus stdin
printf "Demokratie: Herrschaft des Volkes\n" | \
  python3 skills/studypilot/scripts/flashcards.py
```

## Generische Regeln (Mechanismus, nicht personenbezogen)
- **Geschützte-Dateien-Filter:** Vor jeder Verarbeitung prüft die Pipeline den Dateinamen.
  Die verbotenen Muster stehen in einer **Musterdatei**
  (`config/protected_patterns.example.txt` als Vorlage). Trage **echte/private** Muster nur in einer lokalen,
  nicht committeten Datei ein (z. B. `config/protected_patterns.local.txt`).
- **Zitatprüfung Pflicht:** Ohne erkannte Quelle wird das Ergebnis als `unbestätigt` markiert.
  Diese Kennzeichnung ersetzt keinen echten Literatur-/Faktenscheck.
- **Keine Benotungs-/Quiz-Automatik:** nur vorbereiten (Themen, Übungsfragen), nie ein bewertetes Quiz selbst
  beantworten oder übermitteln.
- **Keine Bewertung oder Abgabe:** Keine Note, keine Lösung bewerteter Aufgaben und kein automatisiertes Versenden.
- **Beispieldaten:** Nur `examples/` verwenden. Private Muster oder Inhalte dürfen nicht in `SKILL.md`,
  Skripte, Tests oder Fortschrittsdateien gelangen.
- **Analyse nur auf ausdrückliche Anforderung:** Das optionale Analyse-Feature sendet Dokumenttext über den
  vorhandenen LiteLLM-Router an `gemini-free` oder `groq-free`. Es verwendet keine neuen Anbieter, Schlüssel
  oder kostenpflichtigen Modelle. Ohne aktivierten Router wird eine klare Fehlermeldung geliefert.
- **Quelltreue:** Die Analyse darf keine Fakten, Quellen, Zitate oder Seitenzahlen ergänzen. Zitate müssen
  wortgetreu im extrahierten Text stehen; Seiten und Literaturbelege werden separat geprüft. Unbestätigtes
  bleibt als `unsicher` sichtbar. Autor:innenposition und eigene Einschätzung werden getrennt.
- **Akademische Integrität:** Nur analysieren und beim Lernen vorbereiten. Keine bewerteten Aufgaben lösen,
  keine Quizantworten übermitteln und keine Abgaben erstellen.
- **Keine Kosten:** Der Standard-Summarizer bleibt deterministisch/offline. Die optionale Analyse ist auf die
  vorhandenen kostenlosen LiteLLM-Aliase begrenzt; Schlüssel werden ausschließlich aus der Umgebung gelesen.
- **Gateway:** OpenClaw bleibt an `127.0.0.1`; StudyPilot öffnet keine Ports. Nur Gemini-Embedding-Modus
  ruft den konfigurierten LiteLLM-Endpunkt auf Loopback auf; lokale Embeddings bleiben offline.

## Verbindlicher Ablauf
1. Dateipfad gegen die Musterliste prüfen; bei Treffer `status: blocked` zurückgeben und abbrechen.
2. Dokumente lokal lesen. Optionale PDF-/DOCX-/OCR-Backends werden nur lazy geladen und müssen manuell installiert sein;
   nicht erkennbare Stellen werden markiert, nicht rekonstruiert.
3. Zusammenfassung über den austauschbaren Summarizer erzeugen.
4. Zitatstatus bestimmen und Karteikarten erzeugen.
5. Optional Abschnitte mit `orientation.prioritize_sections(...)` priorisieren.
6. Nur auf ausdrückliche Anforderung die Literatur-Analyse auf page-aware Chunks ausführen; Ergebnisse,
   Zitate und Literaturbelege prüfen und Nicht-Verifizierbares markieren.
7. Nur mit `--store-analysis` die Analyse lokal speichern; Ablage bleibt in der ignorierten `data/`.
   Bibliotheksfunktionen zum Auflisten, Abrufen und Durchsuchen stellt `pipeline.py` bereit.
8. Nur eine ausdrücklich bestätigte Ausgabe weitergeben; unbestätigte Ergebnisse kennzeichnen.
