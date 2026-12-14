# external/ – Andock-Stellen für eigene Forks

Hier hängst du **externe Projekte als eigene Forks** ein, an denen du selbst coden willst. Der Kern von Clanker
bleibt davon unberührt – diese Projekte werden **referenziert** (als Git-Submodul auf deinen Fork), nicht in dieses
Repo hineinkopiert. Ihre Lizenzen bleiben bestehen (siehe `../ATTRIBUTION.md`).

## Wichtig: Du arbeitest an deinem **Fork**, nicht am Original
Am Original hast du keine Schreibrechte. Also: erst **forken**, dann deinen Fork als Submodul einhängen.

## OpenJarvis (Stanford/SAIL, Apache-2.0)
Original: https://github.com/open-jarvis/OpenJarvis
1. Original auf GitHub **forken** → du bekommst `omarkullab59-alt/OpenJarvis`.
2. Fork als Submodul einhängen:
   ```
   git submodule add https://github.com/omarkullab59-alt/OpenJarvis external/openjarvis
   git commit -m "OpenJarvis-Fork als Submodul eingehängt"
   git push
   ```
3. Arbeiten: in `external/openjarvis/` ändern, dort committen/pushen (geht in deinen Fork).

## Ultron (ModelScope – NICHT Stanford; Lizenz prüfen)
Original: https://github.com/modelscope/ultron
1. Original **forken** → `omarkullab59-alt/ultron`.
2. Fork als Submodul einhängen:
   ```
   git submodule add https://github.com/omarkullab59-alt/ultron external/ultron
   git commit -m "Ultron-Fork als Submodul eingehängt"
   git push
   ```
3. Arbeiten: in `external/ultron/` ändern, dort committen/pushen.

## Nach dem Klonen auf einem neuen Rechner
Submodule werden nicht automatisch mitgeladen:
```
git clone --recurse-submodules <dein clanker-Repo>
# oder nachträglich:
git submodule update --init --recursive
```

## Ehrlicher Hinweis
OpenJarvis und Ultron sind **Lern-/Experimentierspielwiesen** – nicht der Hauptmotor (das bleibt OpenClaw).
Erst Phase 1–3 (Kern + erstes Modul) stabil, dann hier dran basteln, damit du dich nicht verzettelst.
