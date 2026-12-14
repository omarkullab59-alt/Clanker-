# skills/ – Module als OpenClaw-Skills

Hier liegen die Module, die den universellen Kern erweitern. Jedes Modul ist ein OpenClaw-Skill:
ein Unterordner mit einer `SKILL.md` (YAML-Frontmatter + Anweisungen) und optionalem Code unter `scripts/`.

Module sind **Add-ons**, nicht Teil des Kerns. **Private oder persönliche Module** (mit eigenen Daten, Regeln oder
vertraulichem Inhalt) gehören **nicht** in dieses öffentliche Repo, sondern in ein **eigenes, privates Repo** und
werden dort lokal eingehängt. Dieses Repo enthält nur den anwendungsneutralen Kern und ggf. generische Beispiel-Module.

Aufbau eines Moduls:
```
skills/<modulname>/
├─ SKILL.md            # Beschreibung + Regeln
└─ scripts/            # optionaler Code
```
