# Masterplan Clanker (Kurzfassung)

Vollständige Fassung liegt im Claude-Projekt „Omars Projekte" („Masterplan Clanker"). Hier die Kurzfassung fürs Repo.

## Leitidee
Clanker = **universelles** Dach/Koordinator über allen KIs und Werkzeugen. Der Kern ist anwendungsneutral; Fachliches
steckt in **Modulen** (erstes Modul: StudyPilot).
Grundprinzip: **zusammensetzen statt alles neu bauen.** Eigener Aufwand fließt in die Module und ihre Stärken,
nicht in den Unterbau.
Erfolg = funktionierendes, vorführbares Projekt – nicht GitHub-Sterne.

## Kern-Architektur (universell)
OpenClaw (Motor) · LiteLLM (Router) · Ollama (optional lokal) · n8n (Automatisierung) · Claude Pro (CEO/Qualität).
Später: Ultron (geteiltes Gedächtnis), Whisper (Sprache).
OpenJarvis (Apache-2.0) = Rückfall. Ultron und OpenJarvis laufen **nicht** parallel als zweiter Motor.

## Module
Fachliches kommt als Modul dazu (OpenClaw-Skill + optionale n8n-Workflows). Siehe `docs/MODULE.md`.
Erstes Modul: **StudyPilot** (inkl. Zitatprüfung, Anki/FSRS, ILIAS, ERM-Sperre, keine Quiz-Automatik).

## Harte Regeln (Kern)
Keine KI-Kosten; lokale Modelle optional; nur offizielle/quelloffene Wege; Schlüssel nur in `.env`; Bestätigung bei
Unumkehrbarem; Lizenzen beachten. Modul-spezifische Regeln stehen beim Modul.

## Rahmen
Windows-PC (16 GB VRAM/RAM) → OpenClaw unter WSL2. Heim-WLAN ohne Router-Zugriff → Fernzugriff per Tailscale/
Remote Desktop, keine Portfreigaben. Hosting für Dauerbetrieb noch offen.
