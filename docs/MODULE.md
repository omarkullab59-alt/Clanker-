# Module

Der Clanker-Kern ist universell. Fachliches kommt als Modul dazu – jeweils als OpenClaw-Skill (Ordner unter `skills/`)
mit optionalen n8n-Workflows (`workflows/`). Jedes Modul bringt seine eigenen Regeln und Werkzeuge mit.

## Modul 1: StudyPilot (KI-Lernassistent)
Erstes Modul. Bereitet Studienliteratur auf und unterstützt die Prüfungsvorbereitung.

**Funktionen**
- Zusammenfassungen und Erklärungen zum Vorlesungsstoff.
- **Orientierungsmodus:** Folien geben Struktur/Wichtigkeit vor, Aufgaben das vertiefte Wissen; Unwichtiges knapp.
- Lernzettel (1 A4-Seite) und Karteikarten.

**Modul-Werkzeuge (nur in diesem Modul, nicht im Kern)**
- **FSRS** – Wiederhol-Algorithmus für Karteikarten.
- **AnkiConnect** – Karten nach Anki schreiben.
- **ILIAS** – Studien-Dateien (nur offizieller Weg / eigener Login, kein unbeaufsichtigtes Scraping).
- n8n-Workflow (geplant): ILIAS → neue Dateien → Lernzettel → Anki.

**Modul-Regeln (zwingend, gelten nur hier)**
- **Zitatprüfung Pflicht:** jede inhaltliche Aussage mit Beleg.
- **ERM-Sperre:** ERM-Skript / „Introduction to Political Methodology“ (Prof. Shikano) nie in eine KI geben;
  als Dateifilter umsetzen.
- **Keine Quiz-/Bonus-Automatik:** nur vorbereiten (Themen, Selbsttest mit Erklärungen), das bewertete Quiz nie
  selbst beantworten oder übermitteln.

## Weitere Module (offen)
Platzhalter – z. B. Verwaltung/GovTech, Recherche, Schreiben. Kommen als eigene Skills dazu, sobald der Kern steht.
