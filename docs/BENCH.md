# Mess-Harness (Optimierung)

Grundsatz: **erst messen, dann optimieren** – nur gemessene Zahlen behaupten.

## Was es misst
Pro Operation: End-to-End-Zeit, geschätzte In-/Out-Tokens (≈4 Zeichen/Token, klar als
Schätzung gekennzeichnet) und Erfolg. `compare_baseline()` liefert die prozentuale
Vorher/Nachher-Änderung (negativ = Verbesserung).

## Nutzung
- **Offline/Logik:** `scripts/bench.py` als Modul importieren (`measure`, `run_suite`,
  `to_markdown`, `save_report`, `compare_baseline`) – braucht kein Netz, voll testbar.
- **Live (echte Zahlen):** auf einer laufenden Instanz mit Key:
  ```
  python3 scripts/bench.py --live --out bench/baseline.json
  ```
  Misst Standard-Chat-Fälle gegen das lokale Cockpit (127.0.0.1:18790) und speichert den Report.
  Ohne `--live` wird bewusst nichts gemessen.

## Ablauf der Optimierung
1. Baseline live aufnehmen → 2. Optimieren (Caching/Streaming/Map-Reduce) →
3. erneut messen → 4. `compare_baseline()` zeigt die Verbesserung in Zahlen (im PR dokumentieren).

Reports (`bench/`) sind gitignored – sie werden bei Bedarf neu erzeugt.
