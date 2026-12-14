#!/usr/bin/env python3
"""Generische StudyPilot-Guards: Filter für geschützte Dateien + Zitatprüfung.

Enthält KEINE personenbezogenen Daten. Die verbotenen Datei-Muster kommen aus einer
Muster-Datei (ein Muster pro Zeile, Regex, '#' = Kommentar). Echte/private Muster
gehören in eine lokale, nicht committete Datei – nicht in dieses öffentliche Repo.
"""

import re
import sys
from collections.abc import Iterable
from pathlib import Path, PurePath

CITATION_PATTERN = re.compile(r"(?:\[[^\]]+\]|\([^)]*(?:19|20)\d{2}[^)]*\))")


def load_patterns(
    patterns_files: str | Path | Iterable[str | Path],
) -> list[re.Pattern]:
    if isinstance(patterns_files, (str, Path)):
        files = [Path(patterns_files)]
    else:
        files = [Path(item) for item in patterns_files]

    patterns: list[re.Pattern] = []
    for patterns_file in files:
        for raw in patterns_file.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line and not line.startswith("#"):
                patterns.append(re.compile(line, re.IGNORECASE))
    return patterns


def is_protected(filename: str, patterns: list[re.Pattern]) -> bool:
    name = re.sub(r"[_-]+", " ", PurePath(filename).name)
    return any(p.search(name) for p in patterns)


def has_citation(text: str) -> bool:
    return bool(CITATION_PATTERN.search(text))


def main() -> int:
    args = sys.argv[1:]
    if len(args) >= 3 and args[0] == "protected-check":
        if args[1] == "--patterns":
            try:
                separator = args.index("--", 2)
            except ValueError:
                print(
                    "usage: studypilot_guard.py protected-check --patterns "
                    "<file> [<file>...] -- <filename>",
                    file=sys.stderr,
                )
                return 2
            pattern_files = args[2:separator]
            filenames = args[separator + 1:]
            if not pattern_files or len(filenames) != 1:
                print(
                    "usage: studypilot_guard.py protected-check --patterns "
                    "<file> [<file>...] -- <filename>",
                    file=sys.stderr,
                )
                return 2
            filename = filenames[0]
        else:
            patterns_file = args[1]
            if len(args) != 3:
                print(
                    "usage: studypilot_guard.py protected-check "
                    "<patterns_file> <filename>",
                    file=sys.stderr,
                )
                return 2
            pattern_files = [patterns_file]
            filename = args[2]

        patterns = load_patterns(pattern_files)
        if is_protected(filename, patterns):
            print("BLOCKED: file matches a protected pattern")
            return 1
        print("ALLOWED")
        return 0
    if len(args) >= 2 and args[0] == "citation-check":
        text = " ".join(args[1:])
        if has_citation(text):
            print("CITATION_PRESENT")
            return 0
        print("CITATION_MISSING")
        return 1
    print(
        "usage: studypilot_guard.py protected-check <patterns_file> <filename>\n"
        "       studypilot_guard.py protected-check --patterns <file> [<file>...] -- <filename>\n"
        "       studypilot_guard.py citation-check <text>",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
