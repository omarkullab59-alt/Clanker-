#!/usr/bin/env python3
"""Offline-Prüfungen für scripts/preflight.sh."""

import errno
import re
import socket
import sys

VARIABLE_PATTERN = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")


def parse_assignments(text: str) -> dict[str, str]:
    assignments: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = VARIABLE_PATTERN.match(line)
        if match:
            value = match.group(2).strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
                value = value[1:-1]
            assignments[match.group(1)] = value
    return assignments


def missing_variables(example_text: str, env_text: str) -> list[str]:
    required = parse_assignments(example_text)
    configured = parse_assignments(env_text)
    return sorted(
        name
        for name in required
        if not configured.get(name, "").strip()
    )


def port_is_free(port: int) -> bool:
    sockets: list[socket.socket] = []
    try:
        for family, address in (
            (socket.AF_INET, ("0.0.0.0", port)),
            (socket.AF_INET6, ("::", port)),
        ):
            try:
                listener = socket.socket(family, socket.SOCK_STREAM)
                if family == socket.AF_INET6:
                    listener.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
                listener.bind(address)
                sockets.append(listener)
            except OSError as exc:
                if "listener" in locals():
                    listener.close()
                # Nur ein echtes "Adresse bereits belegt" bedeutet: Port nicht frei.
                if exc.errno == errno.EADDRINUSE:
                    return False
                # Andere Fehler (z. B. keine IPv6-Unterstützung) betreffen nur diese
                # Protokollfamilie – der Port kann auf der anderen trotzdem frei sein.
                continue
        return True
    except OSError:
        return False
    finally:
        for listener in sockets:
            listener.close()


def main(args: list[str]) -> int:
    if len(args) == 3 and args[0] == "env":
        from pathlib import Path

        example_text = Path(args[1]).read_text(encoding="utf-8")
        env_text = Path(args[2]).read_text(encoding="utf-8") if Path(args[2]).exists() else ""
        missing = missing_variables(example_text, env_text)
        if missing:
            print(" ".join(missing))
            return 1
        return 0
    if len(args) == 2 and args[0] == "port":
        port = int(args[1])
        if port_is_free(port):
            return 0
        print(str(port))
        return 1
    print("usage: preflight_checks.py env <example> <env> | port <port>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
