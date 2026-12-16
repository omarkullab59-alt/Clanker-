# n8n-Workflows

Diese neutralen Exporte bleiben inaktiv (`active: false`) und enthalten keine Zugangsdaten:

- `clanker-smoke-test.json` prüft den lokalen Cockpit-Status.
- `clanker-doc-to-flashcards.json` sendet ein neutrales Beispieldokument an das Cockpit und schreibt dessen TSV-Karten
  in einen konfigurierbaren lokalen Pfad.
- `weekly-update-template.json` verarbeitet das Beispieldokument wöchentlich oder manuell.

Import, Ausführung, Zeitplan, Loopback-/Docker-Hinweise und private Overlays sind in [`docs/N8N.md`](../docs/N8N.md)
dokumentiert. Modul-spezifische oder private Workflows gehören in ein separates privates Repository, nicht in diesen
universellen Kern.
