import importlib.util
from pathlib import Path

import pytest


ROOT = Path(__file__).parents[1]
SCRIPT = ROOT / "skills/computer/scripts/computer.py"
SPEC = importlib.util.spec_from_file_location("computer_stub", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


@pytest.mark.parametrize(
    "command",
    [
        "rm -rf /tmp/example",
        "mkfs.ext4 /dev/test",
        ":(){ :|:& };:",
        "dd if=/dev/zero of=/tmp/example",
        "shutdown now",
        "SHUTDOWN -h now",
    ],
)
def test_dangerous_commands_are_always_blocked(command):
    dry_run = MODULE.run_command(command)
    confirmed = MODULE.run_command(command, confirm=True)

    assert dry_run["status"] == "blocked"
    assert confirmed["status"] == "blocked"


def test_without_confirmation_returns_dry_run_text():
    result = MODULE.run_command("echo Hallo")

    assert result["status"] == "dry_run"
    assert result["text"] == "WÜRDE AUSFÜHREN: echo Hallo"


def test_confirmed_stub_never_executes_but_reports_confirmation():
    result = MODULE.run_command("echo Hallo", confirm=True)

    assert result["status"] == "confirmed_stub"
    assert result["text"] == "WÜRDE AUSFÜHREN: echo Hallo"


def test_allowlist_accepts_only_listed_commands():
    assert MODULE.run_command("echo Hallo", allow=["echo"])["status"] == "dry_run"
    assert MODULE.run_command("printf Hallo", allow=["echo"])["status"] == "not_allowed"


def test_allowlist_and_confirmation_are_not_an_execution_gateway():
    result = MODULE.run_command("echo Hallo", confirm=True, allow=["echo"])

    assert result["status"] == "confirmed_stub"
    assert result["text"] == "WÜRDE AUSFÜHREN: echo Hallo"


@pytest.mark.parametrize("command", ["", "   ", None])
def test_empty_command_is_invalid(command):
    result = MODULE.run_command(command)

    assert result["status"] == "invalid"
