# n8n mit Clanker

## Importieren und ausführen

1. Starte das Cockpit lokal mit `python3 scripts/cockpit_server.py`. Es bindet ausschließlich an
   `127.0.0.1:18790`.
2. In n8n **Workflows → Import from File** wählen und eine Datei aus `workflows/` importieren.
3. `clanker-smoke-test.json` manuell ausführen, um `/api/status` zu prüfen.
   `weekly-update-template.json` verarbeitet ein neutrales Beispieldokument und zeigt die Cockpit-Antwort.
4. `clanker-doc-to-flashcards.json` im Knoten **Workflow Settings** öffnen und `{{OUTPUT_DIR}}` durch einen
   beschreibbaren Pfad im Dateisystem der n8n-Ausführungsumgebung ersetzen. Der Zielordner muss bereits existieren.
   Der Workflow schreibt `clanker-cards.tsv` dorthin.
5. Alle Exporte sind zunächst inaktiv. Ein Schedule-Trigger startet erst, wenn der Workflow in n8n aktiviert wird.
   Zeit und Intervall lassen sich im jeweiligen Schedule-Trigger ändern; prüfe Zeitzone und Zielpfad vor Aktivierung.

Die Automationen senden nur das enthaltene neutrale Beispieldokument an Clanker. Sie enthalten keine Credentials und
nutzen keine kostenpflichtigen Dienste.

## Loopback und Docker

Die Workflows verwenden absichtlich `http://127.0.0.1:18790`. `127.0.0.1` bezeichnet immer den Netzwerk-Namespace
des Prozesses, der die Anfrage stellt. Läuft n8n im Standard-Docker-Bridge-Netz aus `docker-compose.yml`, zeigt diese
Adresse auf den n8n-Container und nicht auf das Cockpit des Hosts. In dieser Standardkonfiguration können die
Workflows den Host daher nicht erreichen. Verwende n8n nur in einer Umgebung, die sicheren lokalen Zugriff auf das
Cockpit hat, oder richte eine ausdrücklich geprüfte private Verbindung ein. Das Cockpit darf dafür nicht an
`0.0.0.0` oder eine öffentliche Adresse gebunden werden.

## Private Overlays

Persönliche Automationen gehören außerhalb dieses öffentlichen Repositories, zum Beispiel in ein eigenes privates
Repository oder als lokaler Workflow-Import. Verwende nur eigene Konten und offizielle APIs/Integrationen, beachte
deren Nutzungsbedingungen und lege Credentials ausschließlich im n8n-Credential-Speicher oder in lokalen Secrets ab.
Keine Login-Scrapes, fremden Cookies, persönlichen Dokumente, Kurskennungen oder Zugangsdaten in öffentliche Workflows
oder Commits aufnehmen.
