# Cockpit-Prototyp (visuelle Vorlage für Phase 6a)

`index.html` ist ein eigenständiger, interaktiver **Design-Prototyp** des Clanker-Cockpits – die visuelle Vorlage,
nach der das echte Dashboard in Phase 6a gebaut wird.

- **Daten sind simuliert** (kein echter Gateway-Anschluss). Die Live-Anbindung an OpenClaw/LiteLLM ist der Phase-6a-Ausbau.
- Eigener Sci-Fi-Kommando-Look nach `docs/PHASEN.md` (Phase 6) und der Design-Richtung: Blauschwarz `#0A0E14`,
  Teal/Cyan/Bernstein/Rot, Puls-Ring, Status-Karten, Geräteliste, Chat, Aktivitäts-Log, Rasterlinien + Scanline.
- **Zustands-Farblogik:** idle = Teal, hört zu = Cyan, arbeitet = Bernstein, Bestätigung nötig = Rot (immer zusätzlich Text/Icon, nicht nur Farbe).
- **Keine fremden Marken/Designs** (kein JARVIS/Iron-Man-HUD, keine CIS-/Republik-Embleme). Eigenes Clanker-Zeichen.
- Anwendungsneutral: keine privaten/nutzer-spezifischen Inhalte.

Öffnen: Datei im Browser öffnen. Zum Ausprobieren eine Nachricht ins Chat-Feld tippen; ein Text mit „löschen" zeigt
den roten Bestätigungs-Zustand (Freigabe-Gate).
