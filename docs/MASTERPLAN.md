# Masterplan Clanker (Kurzfassung)

Vollständige Fassung liegt im Claude-Projekt „Omars Projekte" („Masterplan Clanker"). Hier die Kurzfassung fürs Repo.

## Leitidee
Clanker = **universelles** Dach/Koordinator über allen KIs und Werkzeugen. Der Kern ist anwendungsneutral; Fachliches
steckt in **Modulen**.
Grundprinzip: **zusammensetzen statt alles neu bauen.** Eigener Aufwand fließt in die Module und ihre Stärken,
nicht in den Unterbau.
Erfolg = funktionierendes, vorführbares Projekt – nicht GitHub-Sterne.

## Kern-Architektur (universell)
OpenClaw (Motor) · LiteLLM (Router) · Ollama (optional lokal) · n8n (Automatisierung) · Claude Pro (CEO/Qualität).
Später: Ultron (geteiltes Gedächtnis), Whisper (Sprache).
OpenJarvis (Apache-2.0) = Rückfall. Ultron und OpenJarvis laufen **nicht** parallel als zweiter Motor.

## Module
Fachliches kommt als Modul dazu (OpenClaw-Skill + optionale n8n-Workflows). Siehe `docs/MODULE.md`.
**Private/persönliche Module liegen in einem eigenen, privaten Repo** und werden lokal eingehängt – nicht hier im Kern.

## Harte Regeln (Kern)
Keine KI-Kosten; lokale Modelle optional; nur offizielle/quelloffene Wege; Schlüssel nur in `.env`; Bestätigung bei
Unumkehrbarem; Lizenzen beachten. Modul-spezifische Regeln stehen beim jeweiligen Modul.

## Betrieb
OpenClaw läuft lokal (Linux nativ, Windows via WSL2) oder in einem Codespace zum Testen. Gateway nur auf 127.0.0.1,
nicht öffentlich exponieren; Fernzugriff ggf. per Tailscale. Dauer-Hosting noch offen.
