# Copilot-Anweisungen für Clanker

Gilt für alle Vorschläge und Agenten-Aktionen in diesem Repo. Vollständige Fassung: `../CLAUDE.md`.

- **`main` ist universell/anwendungsneutral.** Nie Privates oder Uni-/Nutzer-Spezifisches committen.
  Private Module gehören in ein separates, privates Repo.
- **Keine KI-Kosten:** nur kostenlose Anbieter (Gemini/Groq/OpenRouter). Lokale Modelle (Ollama) nur optional.
- **Schlüssel nur in `.env` / Secrets**, nie committen (steht in `.gitignore`). Keine Secrets in Code/Commits/Messages.
- Nur offizielle/quelloffene Wege; kein Login-Scraping, keine fremden Cookies.
- Externe Tools referenzieren/installieren, nicht hineinkopieren; Lizenzen in `ATTRIBUTION.md` nennen.
- OpenClaw-Gateway nur an `127.0.0.1`, nicht öffentlich.
- Bei Unumkehrbarem/Sicherheitskritischem (Ports öffentlich, Geld, Löschen außerhalb Projekt, fremde Skills
  aktivieren): erst nachfragen.
- Architektur: OpenClaw = einziger Motor; OpenJarvis = Rückfall; Ultron = später; nicht parallel.
- Fortschritt in `docs/FORTSCHRITT.md` eintragen.
