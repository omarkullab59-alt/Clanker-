# Clanker Cockpit

`index.html` enthält die TRIAD-Oberfläche. Statusinformationen werden zur Laufzeit
vom lokalen Cockpit-Server gelesen; nicht verfügbare oder unbekannte Werte werden
als solche angezeigt. Das Cockpit erfindet keine Kontingent-, Aufgaben- oder
Gerätestatus.

Start aus dem Repository-Root:

```bash
py -3 scripts/cockpit_server.py --port 18790
```

Danach ist die Oberfläche unter `http://127.0.0.1:18790/` erreichbar. Der Server
lehnt andere Bind-Adressen als `127.0.0.1` ab. `CLANKER_MODEL` konfiguriert das
Modell; `LITELLM_MASTER_KEY` oder `CLANKER_LLM_KEY` aktiviert die LiteLLM-Anbindung.
`BRAVE_API_KEY` konfiguriert die Websuche. Das Netzwerk wird nicht auf Erreichbarkeit
geprüft, und die Fallback-Konfiguration eines externen Routers ist für das Cockpit
nicht sichtbar.
