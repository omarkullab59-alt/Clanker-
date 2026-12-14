# Masterplan Clanker (Kurzfassung)

Vollständige Fassung liegt im Claude-Projekt „Omars Projekte" („Masterplan Clanker"). Hier die Kurzfassung fürs Repo.

## Leitidee
Clanker = Dach/Koordinator über allen KIs und Werkzeugen. StudyPilot = erstes Modul.
Grundprinzip: **zusammensetzen statt alles neu bauen.** Eigener Aufwand fließt in das Alleinstellungsmerkmal
(Nische Studium/Verwaltung + Zitatprüfung), nicht in den Unterbau.
Erfolg = funktionierendes, vorführbares Projekt – nicht GitHub-Sterne.

## Architektur
OpenClaw (Motor) · LiteLLM (Router) · Ollama (optional lokal) · StudyPilot (Modul/Skill) · n8n (Automatisierung) ·
Claude Pro (CEO/Qualität). Später: Ultron (geteiltes Gedächtnis), Whisper (Sprache), FSRS (Karten).
OpenJarvis (Apache-2.0) = Rückfall. Ultron und OpenJarvis laufen **nicht** parallel als zweiter Motor.

## Harte Regeln
Siehe README. Wichtig: keine KI-Kosten; lokale Modelle optional; Schlüssel nur in `.env`; Zitatprüfung Pflicht;
ERM-Sperre; keine Quiz-/Bonus-Automatik; Lizenzen beachten.

## Rahmen
Windows-PC (16 GB VRAM/RAM) → OpenClaw unter WSL2. Heim-WLAN ohne Router-Zugriff → Fernzugriff per Tailscale/
Remote Desktop, keine Portfreigaben. Hosting für Dauerbetrieb noch offen.
