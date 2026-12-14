# Grundregeln für Clanker (für Claude Code & andere Agenten)

Diese Datei gilt für jede Arbeit in diesem Repo. Halte dich immer daran.

## Dieses Repo = universeller Kern
1. **`main` ist anwendungsneutral.** Niemals Privates oder Nutzer-/Uni-Spezifisches committen
   (keine persönlichen Daten, keine konkreten Kurse/Dokumente, keine privaten Regeln).
   Private/persönliche Module gehören in ein **separates, privates Repo** und werden lokal eingehängt.
2. Externe Werkzeuge (OpenClaw, LiteLLM, n8n, OpenJarvis, Ultron, …) werden **referenziert/installiert**,
   nicht in dieses Repo hineinkopiert. Lizenzen beachten und in `ATTRIBUTION.md` nennen.

## Kosten & Anbieter
3. **Keine KI-Kosten.** Nur kostenlose Anbieter (Gemini/Groq/OpenRouter), keine kostenpflichtigen APIs/Fallbacks.
4. Lokale Modelle (Ollama) nur **optional**, nie Pflicht, nie Hauptmotor.

## Sicherheit
5. **Schlüssel nur in `.env` / Secrets.** `.env` steht in `.gitignore` und wird **nie** committet.
   Keine Keys/Passwörter in Code, Commits oder Commit-Messages.
6. Nur offizielle/quelloffene Wege. Kein Login-Scraping, keine fremden Cookies/Zugangsdaten.
7. OpenClaw-Gateway nur an `127.0.0.1` binden – **nicht** öffentlich ins Internet stellen.

## Zusammenarbeit & Vorgehen
8. **Handeln nur mit Bestätigung** bei Unumkehrbarem/Sicherheitskritischem: Ports öffentlich stellen, Geld ausgeben,
   Dateien außerhalb des Projektordners löschen, fremde Skills aktivieren (gelten als nicht vertrauenswürdig).
9. Fortschritt in `docs/FORTSCHRITT.md` protokollieren; beim Pausieren eine Zeile `WEITER HIER: …` setzen;
   regelmäßig mit klaren Nachrichten committen.
10. **Architektur:** OpenClaw ist der **eine** Motor. OpenJarvis (Apache-2.0) ist Rückfall, Ultron eine Schicht für
    später – **nicht** parallel als zweiter Motor. Erst eine Schicht stabil, dann die nächste.

## Module
11. Fachliches kommt als Modul (OpenClaw-Skill unter `skills/`). Modul-spezifische Regeln stehen beim Modul,
    nicht im Kern. Details: `docs/MODULE.md`. Gesamtbild: `docs/MASTERPLAN.md`, Ablauf: `docs/PHASEN.md`.
