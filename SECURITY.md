# Sicherheit fuer Web- und PC-Agenten

- PC- und Web-Aktionen duerfen nur mit einem expliziten Bestätigungs-Gate starten.
- Beide Bereiche laufen mit least privilege in einer isolierten VM oder einem Container.
- Keine Nutzung ohne klare Benutzerfreigabe fuer externe Seiten oder lokale Systeme.
- Nutzungsbedingungen werden eingehalten. Kein Login-Scraping, keine fremden Cookies
  und keine Umgehung von Zugangssperren.
- Schutzmuster und Erlaubnislisten blockieren gefaehrliche oder nicht freigegebene Befehle.
- API-Schluessel und Zugangsdaten liegen ausschliesslich in `.env` oder lokalen Secrets
  und werden niemals in Git, Logs oder Prompts committed.
- Der aktuelle Web-/Computer-Code ist ein reiner Stub und fuehrt keine Netz- oder
  Prozessaenderung aus.
