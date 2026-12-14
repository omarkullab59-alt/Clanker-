# Claude-CEO-/Connector-Schicht (Phase 5)

Diese Schicht beschreibt, wie ein Review-/Leitungsmodell einen Modul-Lauf vorbereitet und bewertet.
Sie ist keine parallele Agenten-Motor-Schicht: OpenClaw bleibt die einzige Ausfuehrungs-Huelle.
Die Repository-Implementierung ist ein offline-faehiger Pruef-Blueprint, kein API-Client.

## Rollen

1. **OpenClaw:** nimmt den Auftrag entgegen, startet den vorgesehenen Modul-Skill und sammelt Ergebnisse.
2. **Claude/CEO:** prueft Ziel, Vorschlag, Belege und Risiken. Claude fuehrt keine Aufgabe selbst aus.
3. **Connector:** verbindet nur offizielle bzw. freigegebene Schnittstellen; private Daten bleiben lokal oder
   in einem privaten Modul-Repositorium.
4. **Freigabe-Gate:** sicherheitskritische oder unumkehrbare Aktionen werden gestoppt, bis eine ausdrueckliche
   Freigabe vorliegt.

## Modul-Lauf

```text
Nutzerauftrag
  -> OpenClaw validiert Modul und Ziel
  -> Modul-Skill erzeugt Plan + Vorschlag
  -> Claude/CEO prueft Plan, Evidenz und Risiken
  -> Bestätigungs-Gate bei Delete/Merge/Deploy/Publish/Public-Port/Geld
  -> freigegebene Ausfuehrung durch OpenClaw
  -> Ergebnis-/Testbericht zurueck an Claude/CEO
  -> Abschluss oder Rueckgabe mit konkreten Abweichungen
```

## Offline-Pruefmodell

`scripts/claude_connector.py` nimmt ein JSON-Objekt von stdin entgegen und gibt eine strukturierte Pruefung aus:

```json
{
  "module": "beispiel-modul",
  "goal": "Pruefbaren Vorschlag vorbereiten",
  "proposed_actions": ["tests", "documentation"],
  "evidence": ["Unit-Test ist gruen"]
}
```

Aufruf:

```bash
printf '{"module":"beispiel-modul","goal":"Vorschlag vorbereiten","proposed_actions":["tests"],"evidence":["Test gruen"]}' |
  py -3 scripts/claude_connector.py --stdin-json
```

Bei sicherheitskritischen Aktionen muss `"confirmation": "approved"` gesetzt sein. Das Skript setzt dann nur den
Status `needs_confirmation` bzw. `approved`; es bestaetigt oder fuehrt nichts automatisch aus.

## Bewertungscheckliste

- Ist das Ziel eindeutig und modul-unabhängig formuliert?
- Sind Vorschlag und erwartetes Ergebnis messbar?
- Sind Tests/Belege vorhanden?
- Enthält der Vorschlag private Daten, Keys oder private Regeln?
- Gibt es eine irreversible oder extern sichtbare Aktion?
- Ist eine Ruecknahme oder ein Minimaltest moeglich?
- Wurde der Nutzerfreigabe-Punkt klar benannt?

## Harte Grenzen

- Keine API-Keys, Tokens oder Secrets im Repo.
- Keine automatische Ausfuehrung von Deploy, Merge, Publish oder öffentlichen Ports.
- Kein Geldtransfer.
- Keine fremden Cookies oder Login-Scraping.
- OpenClaw bleibt der Motor; OpenJarvis nur Rueckfall; Ultron erst spaeter.
- Claude macht Aufgaben nicht selbst, sondern leitet, prueft und fordert Rueckmeldungen ein.
