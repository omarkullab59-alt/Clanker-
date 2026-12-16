# Module

Der Clanker-Kern ist universell und anwendungsneutral. Fachliches kommt als **Modul** dazu – als OpenClaw-Skill
(Ordner unter `skills/`) mit optionalen n8n-Workflows (`workflows/`). Jedes Modul bringt seine eigenen Werkzeuge und
Regeln mit.

## Grundsatz: Privates bleibt privat
Dieses Repo (`main`) enthält **nur** den universellen Kern und ggf. generische Beispiel-Module. **Persönliche oder
private Module** – solche mit eigenen Daten, vertraulichen Regeln oder nutzerspezifischem Inhalt – gehören in ein
**separates, privates Repo** und werden lokal eingehängt (als Skill-Ordner oder privates Submodul). Sie werden hier
**nicht** eingecheckt, damit andere den Kern sauber herunterladen können.

## Ein Modul anlegen
1. Ordner `skills/<modulname>/` mit `SKILL.md` erstellen (Beschreibung, wann der Skill greift, Regeln).
2. Optional reine, testbare Funktionen unter `skills/<modulname>/scripts/` und Workflows unter `workflows/`.
3. OpenClaw lädt eine kompakte Liste der Skills und liest die Datei bei Bedarf.

Das Beispiel-Modul `studypilot` enthält einen reinen Orientierungsmodus
(`prioritize_sections`) und einen Dateifilter, der mehrere Musterdateien laden kann.
Geschützte Muster bleiben lokal; die öffentliche Vorlage enthält nur generische Beispiele.
Die ebenfalls KI-freie `flashcards.py`-Hilfsfunktion erstellt Karten aus
`Begriff: Erklärung`-Zeilen und kann sie als TSV exportieren.

## Generisches Gedächtnis
`scripts/memory/memory.py` bildet einen lokalen Themenbaum mit SQLite und
Vektor-Ähnlichkeitssuche ab. `HashingEmbedder` ist der deterministische Offline-
Fallback; echte Inhalte bleiben lokal/privat und sind durch `.gitignore`
ausgeschlossen. Ein echter Embedder kann später separat ergänzt werden. Ein
semantischer Graph bzw. Ultron ist für eine spätere Erweiterung vorgesehen.

## Dokument-Backends
`skills/studypilot/scripts/document.py::extract_text(path, backend="stub")` liest
`.md` und `.txt` direkt. `extract_document(...)` stellt zusätzlich extrahierte
Seiten und Hinweise zu unsicherer Erkennung bereit; `chunk_document(...)` teilt
Text abschnittsweise und erhält bekannte PDF-/manuelle Seitenbezüge. PDF und DOCX
verwenden `pypdf` bzw. `python-docx` nur per lazy import. Bildbasierte PDFs
verwenden optional OCRmyPDF, Bilder optional pytesseract und Pillow. Fehlende
optionale Abhängigkeiten oder unleserliche Stellen werden als klare Hinweise
zurückgegeben, nicht rekonstruiert. Überschriften, Tabellen und Fußnoten werden
best-effort erkannt; PDF-Layout und OCR bleiben ausdrücklich unsicher.
Abhängigkeiten stehen in `requirements-optional.txt`; sie werden nicht automatisch
installiert. Tests und Standardbetrieb bleiben offline.

## Pipeline und Prompt-Vorlagen
`skills/studypilot/scripts/pipeline.py` verbindet Schutzfilter, Text-Stub,
austauschbaren Summarizer, Zitatstatus und Karteikarten. Ergebnisse ohne erkannte
Zitate werden als „unbestätigt“ markiert; der Standard-Summarizer ist deterministisch
und offline. Die optionale `analysis.py` verarbeitet page-aware Chunks in zwölf
festen Abschnitten, liefert JSON und Markdown und prüft Zitatwortlaut sowie
Seiten-/Literaturbezüge. Dafür wird ausschließlich die vorhandene LiteLLM-Anbindung
mit `gemini-free` oder `groq-free` verwendet; diese Funktion muss ausdrücklich
angefordert werden. Die generischen Vorlagen unter `prompts/` dienen der Zusammenfassung
mit Quellen (`summary_with_citations.md`), der Abschnitts-Priorisierung
(`orientation.md`) und dem Vorbereiten von Karteikarten (`flashcards.md`). Sie sind
Vorlagen, keine automatisch ausgeführten Prompts.

`workflows/weekly-update-template.json` ist ein inaktives, manuell auslösbares
n8n-Gerüst mit Platzhaltern für neue Dateien, Zusammenfassung und Karten.

## Analyse-Cockpit und Export
Das Loopback-Cockpit stellt die gespeicherte StudyPilot-Bibliothek lesend bereit:
Liste, Volltextsuche, Dokumentabruf und eine modellfreie Vergleichsmatrix. Eine
Hochlade-Analyse liefert die zwölf strukturierten Abschnitte; Zitate und
Literaturangaben behalten ihren Prüfstatus, nicht bestätigte Belege bleiben als
„unsicher“ markiert. Markdown ist eingebaut; DOCX und PDF werden bei Bedarf über
optionale Abhängigkeiten exportiert. Fehlt eine Abhängigkeit, meldet der API-Endpunkt
den Ausfall klar, statt einen Erfolg vorzutäuschen.

## Zukuenftige Web-/Computer-Andockung
`skills/web/` stellt validierte, reine Platzhalter fuer Web-Suche und Seitenaufruf bereit;
`skills/computer/` ist ein Befehlsstub, der niemals ausfuehrt. Gefaehrliche Muster werden
immer blockiert, Erlaubnislisten begrenzen Befehle und `confirm=True` bleibt ein Stub-
Bestaetigungsfall. Das Sicherheitsdesign steht in `SECURITY.md`. Browser Use bzw.
Open Interpreter werden erst nach freigegebenem, isoliertem Betrieb angebunden.

## Beispiel-Struktur
```
skills/<modulname>/
├─ SKILL.md
└─ scripts/
```
