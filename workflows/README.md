# n8n-Workflows

Hier liegen exportierte n8n-Workflows als `.json`. In n8n: Workflow öffnen → „Download" → Datei hier ablegen.
Zum Importieren: in n8n „Import from File".

Enthaltene Testdatei:
- `clanker-smoke-test.json` – generischer Minimal-Workflow:
  Manual Trigger → Ergebnis setzen → Zeitstempel und Log erzeugen.
  Der Workflow benötigt keine Anmeldedaten, externen Anbieter oder Netzwerkaufrufe.

Importieren und manuell ausführen:
1. In n8n „Import from File" wählen und `clanker-smoke-test.json` auswählen.
2. Workflow bleibt inaktiv (`active: false`) und wird nicht automatisch ausgeführt.
3. „Execute Workflow" bzw. „Test workflow" startet den Manual Trigger.
4. Das Ergebnis enthält `status: ok`, `result`, `workflowVersion`, `checkedAt` und `log`.

Der Kern ist anwendungsneutral. **Modul-spezifische** Workflows (besonders private) gehören zum jeweiligen Modul in
dessen eigenem (ggf. privaten) Repo, nicht hier in den öffentlichen Kern.
