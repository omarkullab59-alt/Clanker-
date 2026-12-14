---
name: studypilot
description: >
  Generisches Beispiel-Modul: Lern-/Analyse-Assistent. Fasst Studienmaterial mit Belegen zusammen
  (Zitatprüfung Pflicht), erstellt Karteikarten und nutzt einen Orientierungsmodus. Demonstriert, wie ein
  Modul in Clanker eingehängt wird – mit BEISPIEL-Dateien, ohne private Daten.
version: 0.1.0
---

# StudyPilot (Beispiel-Modul)

Dieses Modul zeigt generisch, wie ein Lern-Assistent als OpenClaw-Skill funktioniert. Es arbeitet mit den
**Beispiel-Dateien** unter `examples/`. **Keine privaten/persönlichen Daten hier** – echte Unterlagen und echte
Schutzmuster bleiben außerhalb des öffentlichen Repos.

## Funktionen
- Fasst Material zusammen – **jede Aussage mit Beleg** (Zitatprüfung über `scripts/studypilot_guard.py`).
- Erstellt Karteikarten (Frage/Antwort).
- Orientierungsmodus: Wichtiges priorisieren, Unwichtiges knapp.
- Orientierungsmodus als reine Python-Funktion:
  `scripts/orientation.py::prioritize_sections(sections, importance_hints)`.

## Generische Regeln (Mechanismus, nicht personenbezogen)
- **Geschützte-Dateien-Filter:** Vor jeder Verarbeitung `scripts/studypilot_guard.py protected-check <musterdatei>
  <dateiname>` ausführen. Die verbotenen Muster stehen in einer **Musterdatei**
  (`config/protected_patterns.example.txt` als Vorlage). Trage **echte/private** Muster nur in einer lokalen,
  nicht committeten Datei ein (z. B. `config/protected_patterns.local.txt`).
- **Zitatprüfung Pflicht:** `scripts/studypilot_guard.py citation-check "<text>"` – ohne Beleg nicht ausliefern.
- **Keine Benotungs-/Quiz-Automatik:** nur vorbereiten (Themen, Übungsfragen), nie ein bewertetes Quiz selbst
  beantworten oder übermitteln.
- Keine KI-Kosten; freie Anbieter über LiteLLM; lokale Modelle optional.

## Ausführung (Beispiel)
1. `protected-check` mit der Musterdatei auf den Dateinamen anwenden – bei Treffer abbrechen.
2. Material (z. B. `examples/sample_lecture.md`) zusammenfassen.
3. `citation-check` auf die Zusammenfassung – nur mit Beleg weitergeben.
