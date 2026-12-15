---
name: studypilot
description: >
  Generisches, KI-freies Beispiel-Modul für Offline-Orientierung, Dokumentprüfung,
  Zitatstatus und Karteikarten. Verwendet ausschließlich generische Dateien unter examples/.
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
- Alle Standardfunktionen laufen ohne Anbieter-Key, externe API oder bezahltes Modell.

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
- **Keine Kosten:** Der Standard-Summarizer ist deterministisch/offline. Ein anderer Summarizer darf erst nach
  ausdrücklicher Freigabe ergänzt werden und darf keine Schlüssel oder privaten Daten verarbeiten.
- **Gateway:** OpenClaw bleibt an `127.0.0.1`; StudyPilot öffnet keine Ports und führt keine Netzanfragen aus.

## Verbindlicher Ablauf
1. Dateipfad gegen die Musterliste prüfen; bei Treffer `status: blocked` zurückgeben und abbrechen.
2. Dokumente lokal lesen. Optionale PDF-/DOCX-/OCR-Backends werden nur lazy geladen und müssen manuell installiert sein;
   nicht erkennbare Stellen werden markiert, nicht rekonstruiert.
3. Zusammenfassung über den austauschbaren Summarizer erzeugen.
4. Zitatstatus bestimmen und Karteikarten erzeugen.
5. Optional Abschnitte mit `orientation.prioritize_sections(...)` priorisieren.
6. Nur eine ausdrücklich bestätigte Ausgabe weitergeben; unbestätigte Ergebnisse kennzeichnen.
