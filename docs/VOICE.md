# Stimme im Cockpit

Clanker nutzt **Browser-eigene Sprache** – kostenlos, läuft auf deinem Gerät (iPad/Handy/PC),
belastet den Server **nicht** und braucht keine fremde Sprach-API. Eigenes Design, kein Marken-Nachbau.

## Bedienung
- **🎤 Spracheingabe (STT):** antippen → sprechen. Der erkannte Text wird ins Chat-Feld
  übernommen und gesendet. Sprache: Deutsch (de-DE). Nochmal antippen beendet das Zuhören.
- **🔊 Vorlesen (TTS):** schaltet das Vorlesen der Clanker-Antworten an/aus. Wird automatisch
  mit aktiviert, sobald du per Mikrofon sprichst.
- **Freihand:** Kam deine Eingabe per Stimme, öffnet sich nach dem Vorlesen das Mikrofon wieder –
  so entsteht ein fortlaufendes Gespräch. Bei getippten Eingaben passiert das nicht.

Lange Antworten (z. B. ganze Analysen) werden beim Vorlesen gekürzt; der volle Text steht im Chat.

## Ehrliche Zustände
- Kein Mikrofon-Zugriff → „Mikrofonzugriff verweigert – bitte im Browser erlauben."
- Kein Mikrofon gefunden / nichts gehört → klare Meldung, kein vorgetäuschter Erfolg.
- Browser ohne Web Speech API → die Knöpfe sind deaktiviert und sagen es.

## Hinweise
- Am besten unterstützt in **Chrome/Safari**. Für die Spracherkennung ist eine Internetverbindung
  nötig (der Browser nutzt seinen eigenen Dienst). Es werden **keine** Audiodaten an Clanker gesendet.
- Zugriff läuft über die normale Cockpit-URL (Tailscale/Loopback) – nichts wird öffentlich gestellt.

## Optionaler Server-Pfad (später, nur auf stärkerer Hardware)
Für vollständige Offline-/Privatsprache ließe sich serverseitig eine Pipeline ergänzen:
**Whisper** (Speech-to-Text) → freier Anbieter (LiteLLM) → **Piper** (Text-to-Speech), jeweils
als optionale, lazy geladene Abhängigkeit. **Nicht** auf der schwachen Cloud-VM (4 GB RAM, keine GPU)
aktivieren – das wäre langsam. Sinnvoll nur auf dem eigenen PC mit GPU. Bis dahin ist die
Browser-Sprache der schnelle, kostenlose Standard.
