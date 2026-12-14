import subprocess
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts/preflight.sh"


def test_preflight_shell_syntax_is_valid():
    result = subprocess.run(
        ["bash", "-n", str(SCRIPT)],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr


def test_preflight_does_not_start_services_or_print_values():
    text = SCRIPT.read_text(encoding="utf-8")

    assert "docker compose config --quiet" in text
    assert "docker compose up" not in text
    assert 'source "$ROOT_DIR/.env"' not in text
    assert '. "$ROOT_DIR/.env"' not in text


def _make_mock_command(directory: Path, name: str, body: str) -> None:
    command = directory / name
    command.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    command.chmod(0o755)


def _run_preflight_with_mocks(
    tmp_path: Path,
    docker_exit: int = 0,
    ruby_exit: int = 0,
    missing_env: bool = False,
) -> subprocess.CompletedProcess[str]:
    project = tmp_path / "project"
    bin_dir = tmp_path / "bin"
    (project / "scripts").mkdir(parents=True)
    bin_dir.mkdir()
    (project / "scripts/preflight.sh").write_text(
        SCRIPT.read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (project / ".env.example").write_text("EXAMPLE_KEY=\n", encoding="utf-8")
    (project / ".env").write_text("EXAMPLE_KEY=secret-not-output\n", encoding="utf-8")
    (project / "config").mkdir()
    (project / "config/litellm.config.yaml").write_text("model_list: []\n", encoding="utf-8")
    python_body = (
        'if [ "$2" = env ]; then echo REQUIRED_KEY; exit 1; fi\nexit 0'
        if missing_env
        else "exit 0"
    )
    _make_mock_command(bin_dir, "python3", python_body)
    _make_mock_command(bin_dir, "ruby", f"exit {ruby_exit}")
    _make_mock_command(bin_dir, "docker", f"exit {docker_exit}")

    return subprocess.run(
        ["bash", str(project / "scripts/preflight.sh")],
        check=False,
        capture_output=True,
        text=True,
        env={"PATH": f"{bin_dir}:{Path('/usr/bin')}:/bin"},
    )


def test_preflight_reports_ok_when_all_checks_pass(tmp_path):
    result = _run_preflight_with_mocks(tmp_path, docker_exit=0)

    assert result.returncode == 0
    assert result.stdout.strip() == "OK"
    assert "secret-not-output" not in result.stdout + result.stderr


def test_preflight_reports_compose_failure_without_values(tmp_path):
    result = _run_preflight_with_mocks(tmp_path, docker_exit=1)

    assert result.returncode == 1
    assert result.stdout.strip() == "FEHLER: docker compose config ist fehlgeschlagen"
    assert "secret-not-output" not in result.stdout + result.stderr


def test_preflight_reports_missing_env_variable_name(tmp_path):
    result = _run_preflight_with_mocks(tmp_path, missing_env=True)

    assert result.returncode == 1
    assert result.stdout.strip() == "FEHLER: nicht gesetzte Variablen: REQUIRED_KEY"
    assert "secret-not-output" not in result.stdout + result.stderr


def test_preflight_reports_invalid_yaml(tmp_path):
    result = _run_preflight_with_mocks(tmp_path, ruby_exit=1)

    assert result.returncode == 1
    assert result.stdout.strip() == "FEHLER: config/litellm.config.yaml ist kein gültiges YAML"
