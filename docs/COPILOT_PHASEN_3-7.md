# Clanker – Phasen 3–7 mit Copilot abarbeiten

> **Stand 2026-12-14:** Phasen 1–2 sind **live** auf dem Dauer-Host: OpenClaw-Gateway läuft als systemd-Dienst auf
> `127.0.0.1:18789`, LiteLLM (:4000) + n8n (:5678) laufen, Gemini/Groq als freie Modelle verbunden, Zugriff privat
> über Tailscale. **Nicht neu aufsetzen** – du baust Repo-Code, keine laufenden Dienste.
>
> Grundregeln stehen in `CLAUDE.md` und `.github/copilot-instructions.md`; Gesamtbild in `docs/MASTERPLAN.md`,
> Phasen in `docs/PHASEN.md`, Module in `docs/MODULE.md`. Fortschritt läuft in `docs/FORTSCHRITT.md`.

## Auftrag
Baue den **Repo-Code** für **Clanker Phasen 3–7**, Phase für Phase, in Reihenfolge. Committe nach jedem Teilschritt mit
klarer Nachricht, pflege `docs/FORTSCHRITT.md` (Uhrzeit, was getan, was als Nächstes), setze beim Pausieren
`WEITER HIER: …`.

## Deploy-Schleife (Repo → Live)
Du deployst nicht selbst: Code als Commit/PR → nach Freigabe auf `main` → der Betreiber zieht auf dem Host
`git pull && scripts/bootstrap.sh` (Backup vorher via `scripts/backup.sh`, Rollback via `scripts/restore.sh`).

## Harte Regeln (immer – siehe CLAUDE.md)
- Keine KI-Kosten, keine kostenpflichtigen APIs/Fallbacks. Standard = kostenlose Cloud-KI (Gemini/Groq/OpenRouter).
- Lokale Modelle (Ollama) nur optional, nie Pflicht, nie Hauptmotor.
- Nur offizielle/quelloffene Wege. Kein Login-Scraping, keine fremden Cookies. Lizenzen in `ATTRIBUTION.md` nennen.
- Schlüssel nur in `.env`/Secrets (git-ignoriert) – niemals Keys committen, auch nicht in Commit-Messages.
- `main` bleibt anwendungsneutral; nichts Privates/Uni-Spezifisches. Fachliche Module → eigenes privates Repo.
- Gateway nur an `127.0.0.1`; Zugriff privat über Tailscale, nie öffentlich (kein Funnel).
- Keine fremden Marken/Designs (kein JARVIS/Iron-Man-HUD, keine Star-Wars-CIS/Republik-Embleme/Namen/Logos). Eigenes Design.
- Kein blindes Ausführen von Code aus dem Netz. Alles Neue: Vorschlag/PR → Test (CI) → Freigabe → Deploy → Rollback.

## Wann STOPPEN und fragen (überspringen + genau auflisten, Rest weitermachen)
- Etwas, das nur der Betreiber hat: API-Key (z. B. OpenRouter, Telegram-Token) oder eine Entscheidung.
- Unumkehrbares/Sicherheitskritisches: Port öffentlich stellen, Geld ausgeben, Dateien außerhalb des Projektordners
  löschen, fremde Skills aktivieren, Code automatisch mergen/deployen → Vorschlag, auf Freigabe warten.

---

## Phase 3 – Erstes Beispiel-Modul (Repo-Skill)
1. Neutrales Beispiel-Modul als OpenClaw-Skill unter `skills/<modul>/` ausbauen (Funktionen/Regeln in dessen `SKILL.md`).
   `skills/studypilot/` ist nur Beispiel – mit **Beispieldaten**, nichts Privates.
2. Modul-Regeln (Filter, Zitatprüfung, keine Automatik für bewertete Aufgaben) stehen beim Modul bzw. in `docs/MODULE.md`.
3. Meilenstein: Modul-Aufgabe läuft als Skill-Aufruf sauber durch, Unit-Tests grün.

## Phase 4 – Automatisierung (universell)
1. Generischen n8n-Test-Workflow als `.json` in `workflows/` ausbauen (kein privater Inhalt).
2. Modul-spezifische Workflows gehören zum Modul, nicht in den Kern.
3. Meilenstein: Workflow importierbar und manuell auslösbar, Ergebnis dokumentiert.

## Phase 5 – Claude als CEO/Connector
1. Andock-Schicht entwerfen: Claude prüft Qualität, leitet, baut Skills mit – macht Aufgaben nicht selbst.
2. Bestätigungs-Gate sicherstellen.
3. Meilenstein: dokumentierter Ablauf, wie ein Modul-Lauf angestoßen und bewertet wird.

## Phase 6 – Interface: Cockpit + Stimme  (← „bis zum Interface")
**6a Cockpit (Web-Dashboard):**
1. OpenClaw-natives Dashboard aufsetzen (z. B. dashbot oder OpenVoiceUI – Lizenz prüfen, in `ATTRIBUTION.md` nennen).
2. Nur `127.0.0.1`/Tailscale, nicht öffentlich.
3. Eigenes Sci-Fi-Kommando-Cockpit (inspiriert vom Gefühl, KEIN Marken-Nachbau):
   - Dunkle, ruhige Kommandozentrale; Glas-/Holo-Flächen, dünne Leuchtlinien, viel Schwarzraum.
   - Palette: Hintergrund Blauschwarz (~`#0A0E14`); Primär-Glühen Teal/Cyan; Akzent Bernstein/Orange; Rot sparsam.
   - Zustandslogik (Farbe + Text/Icon): idle=Teal, hört zu=Cyan, arbeitet=Orange, Warnung/Bestätigung=Rot.
   - Bausteine: zentraler Status-/Puls-Ring, Status-Karten (Anbieter+Kontingent, Aufgaben, letzte Antworten),
     Geräte-/Node-Liste, Chat-Panel, Aktivitäts-Log (bestätigungspflichtige Aktionen hervorheben).
   - Typo: lesbare Sans + Monospace für Werte/Logs. Bewegung sparsam; „reduzierte Bewegung" respektieren.
   - Technik: Web (HTML/React, optional 3D-Ring via React Three Fiber), dark, responsiv (iPad/Handy).
   - IP-Grenze: keine JARVIS-/Iron-Man-/CIS-/Republik-Embleme, -Namen, -Logos, -Fonts, -Figuren. Eigenes Clanker-Zeichen.
4. Meilenstein: Cockpit zeigt Live-Status + Chat im eigenen Look, über Tailscale vom iPad erreichbar.

**6b Stimme (lokale Sprach-Pipeline):**
1. Pipeline: openWakeWord → Whisper (STT) → LLM über LiteLLM → Piper/sherpa-onnx (TTS). Als eigener Dienst/Skill.
2. Mikro/Lautsprecher am Host nötig → auf der Cloud-VM nicht testbar; Code vorbereiten, Test markieren.
3. Geräte-/desktopverändernde Aktionen nur mit Bestätigungs-Gate (siehe `skills/computer`).
4. Meilenstein: Weckwort → gesprochene Frage → gesprochene Antwort (Test auf Host mit Mikro).

## Phase 7 – Selbst-Update (kontrolliert, nie blind)
Grundregel: Vorschlag → Test (CI) → Freigabe → Deploy → Rollback.
1. Abhängigkeiten: Renovate oder Dependabot aktivieren → PRs bei neuen Versionen; CI grün; Merge nach Freigabe.
2. Modell-Watch: geplanter Job fragt offizielle Anbieter-Modell-Listen ab und schlägt bessere freie Modelle als PR an
   `config/litellm.config.yaml` vor. Einbau erst nach Freigabe. (Fängt künftig genau die veralteten Modellnamen vom 14.12. ab.)
3. Neue Funktionen/Skills: Entwurf → PR → CI → Freigabe. Fremde Skills erst prüfen, dann mit Bestätigung aktivieren.
4. Gated Auto-Deploy: `main` aktualisiert UND CI grün → Host zieht neue Version (`git pull` + `bootstrap.sh`) nach Backup.
5. Grenzen (hart): kein blindes Herunterladen/Ausführen aus dem Netz; kein Auto-Merge ohne Tests/Review; kein
   unbeaufsichtigtes Selbst-Umschreiben des Kerns, das sofort live geht.
6. Meilenstein: Dependency-PR läuft auf, CI testet, nach Freigabe gemergt, Host aktualisiert sich kontrolliert.

---

## Offene Betreiber-Punkte (vorab, damit nicht gestoppt wird)
- OpenRouter-Modell-ID in `config/litellm.config.yaml` korrigieren (veraltet; nur Fallback).
- Modellnamen-Fix vom Host (`gemini/gemini-flash-latest`, `groq/openai/gpt-oss-20b`) ins Repo zurückspielen.
- `LICENSE`-Platzhalter `<Dein Name>` eintragen.
- Telegram-Token (nur falls Messenger gewünscht) – vom Betreiber, erst nach Freigabe.
