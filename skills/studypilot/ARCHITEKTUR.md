# StudyPilot (Beispiel-Modul) – Architektur-Blaupause

Dies ist eine **neutrale, wiederverwendbare Blaupause** dafür, wie ein größeres Modul aufgebaut sein kann.
Sie beschreibt **Rollen/Bausteine**, keine privaten Inhalte. Die echte, private StudyPilot-App (konkrete
Kurse, Dateien, Zugangsdaten) bleibt in einem **eigenen privaten Repo** und wird lokal eingehängt – sie gehört
**nicht** in den öffentlichen Clanker-Kern (siehe `CLAUDE.md`, Regel 1 & 11).

## Bausteine (generische Rollen)
- **Anbieter-Schicht (Provider-Layer):** spricht mehrere freie KI-Anbieter über eine gemeinsame, OpenAI-kompatible
  Schnittstelle an (bei Clanker: LiteLLM). Wählt pro Aufgabe ein passendes freies Modell und fällt bei
  Limit/Fehler automatisch auf den nächsten Anbieter zurück.
- **Modell-Entdeckung (Discovery):** fragt die **offiziellen** Modell-Listen der Anbieter ab, statt Namen fest zu
  verdrahten. So bleiben die Modelle aktuell, ohne Code-Änderung. → genau das Prinzip von Clankers
  **Phase-7-Modell-Watch**: neue/bessere freie Modelle werden als Vorschlag (PR) eingebracht, Einbau erst nach Freigabe.
- **Dokument-Verarbeitung:** PDF/Text einlesen, in saubere Abschnitte zerlegen (bei Clanker: Docling/Tesseract optional).
- **Wissensabruf (RAG):** relevante Stellen zu einer Frage finden und dem Modell als Kontext mitgeben;
  Antworten mit Quellenangabe, unbestätigte Zitate als „unbestätigt" markieren.
- **Orientierung/Planung:** Lernstoff strukturieren, Prioritäten/Termine ableiten.
- **Karteikarten:** aus Stoff Frage-Antwort-Paare erzeugen und als TSV exportieren (z. B. für Anki).
- **Benachrichtigung:** Status/Ergebnisse über einen Messenger melden (optional, erst nach Freigabe; z. B. Telegram/Discord).
- **Konnektoren:** offizielle, quelloffene Wege zu Ablagen (z. B. Google Drive, Microsoft Graph) – **kein**
  Login-Scraping, keine fremden Cookies (siehe `SECURITY.md`).

## Freie Wissensquellen (Tools)
Siehe `config/sources.example.txt` – kostenlose Quellen wie OpenAlex, Semantic Scholar, CORE, DIP Bundestag,
Crossref/Wikipedia. Nur Variablennamen, keine Keys. Diese Quellen sind **modul-spezifisch** und gehören zum Modul.

## Harte Grenzen (gelten auch für dieses Modul)
- Keine KI-Kosten: nur kostenlose Anbieter. Bezahlmodelle (z. B. Azure OpenAI) sind **nicht** Teil des Kerns.
- Keine Keys im Repo – nur `.env`-Referenzen (Werte lokal/auf dem Host).
- Keine Automatik für bewertete/benotete Aufgaben: das Modul **bereitet vor**, beantwortet/übermittelt aber keine
  bewerteten Quizze/Bonusaufgaben selbst.
- Sicherheitskritische/unumkehrbare Aktionen nur mit Bestätigungs-Gate.
