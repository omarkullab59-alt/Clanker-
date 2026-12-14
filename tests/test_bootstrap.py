import os
import shutil
import subprocess
from pathlib import Path


ROOT = Path(__file__).parents[1]


def bootstrap_fixture(tmp_path: Path) -> tuple[Path, Path, Path]:
    project = tmp_path / "project"
    scripts = project / "scripts"
    scripts.mkdir(parents=True)
    for relative in (
        "bootstrap.sh",
        "install.sh",
        "preflight.sh",
    ):
        shutil.copy(ROOT / "scripts" / relative, scripts / relative)
    shutil.copy(ROOT / "scripts/preflight_checks.py", scripts / "preflight_checks.py")
    (project / "config").mkdir()
    shutil.copy(ROOT / "config/litellm.config.yaml", project / "config/litellm.config.yaml")
    shutil.copy(ROOT / "docker-compose.yml", project / "docker-compose.yml")
    shutil.copy(ROOT / ".env.example", project / ".env.example")
    (project / ".env").write_text(
        "\n".join(f"{name}=sample" for name in ("GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "LITELLM_MASTER_KEY"))
        + "\n",
        encoding="utf-8",
    )

    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    docker_log = tmp_path / "docker.log"
    (fake_bin / "docker").write_text(
        "#!/usr/bin/env bash\n"
        "printf '%s\\n' \"$*\" >> \"$DOCKER_LOG\"\n"
        "if [[ \"$*\" == 'info' ]]; then exit 0; fi\n"
        "if [[ \"$*\" == 'compose ps --services --status running' ]]; then\n"
        "  if [[ \"${FAKE_SERVICES_RUNNING:-false}\" == true ]]; then printf 'litellm\\nn8n\\n'; fi\n"
        "  exit 0\n"
        "fi\n"
        "if [[ \"$*\" == 'compose config --quiet' ]]; then exit 0; fi\n"
        "if [[ \"$*\" == 'compose version' ]]; then exit 0; fi\n"
        "if [[ \"$*\" == 'compose up -d' ]]; then exit 0; fi\n"
        "exit 1\n",
        encoding="utf-8",
    )
    (fake_bin / "ruby").write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
    (fake_bin / "curl").write_text(
        "#!/usr/bin/env bash\nprintf '200'\n", encoding="utf-8"
    )
    (fake_bin / "python3").write_text(
        "#!/usr/bin/env bash\n"
        "if [[ \"$1\" == scripts/preflight_checks.py && \"$2\" == env ]]; then exit 0; fi\n"
        "if [[ \"$1\" == scripts/preflight_checks.py && \"$2\" == port ]]; then\n"
        "  if [[ \"${FAKE_PORTS_BUSY:-false}\" == true && \",${PREFLIGHT_SKIP_PORTS:-},\" != *\",$3,\"* ]]; then echo \"$3\"; exit 1; fi\n"
        "  exit 0\n"
        "fi\n"
        f"exec {shutil.which('python3')} \"$@\"\n",
        encoding="utf-8",
    )
    for executable in fake_bin.iterdir():
        executable.chmod(0o755)
    return project, fake_bin, docker_log


def run_bootstrap(
    project: Path,
    fake_bin: Path,
    docker_log: Path,
    *args: str,
    extra_env: dict[str, str] | None = None,
):
    env = {
        **os.environ,
        "PATH": f"{fake_bin}:{os.environ['PATH']}",
        "DOCKER_LOG": str(docker_log),
        **(extra_env or {}),
    }
    return subprocess.run(
        ["bash", str(project / "scripts/bootstrap.sh"), *args],
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_check_mode_does_not_install_or_start_services(tmp_path):
    project, fake_bin, docker_log = bootstrap_fixture(tmp_path)

    result = run_bootstrap(project, fake_bin, docker_log, "--check")

    assert result.returncode == 0, result.stderr + result.stdout
    assert "nichts installiert oder gestartet" in result.stdout
    assert "compose up -d" not in docker_log.read_text(encoding="utf-8")


def test_bootstrap_runs_compose_and_checks_local_endpoints(tmp_path):
    project, fake_bin, docker_log = bootstrap_fixture(tmp_path)

    result = run_bootstrap(project, fake_bin, docker_log)

    assert result.returncode == 0, result.stderr + result.stdout
    assert "LiteLLM /v1/models erreichbar" in result.stdout
    assert "n8n-Port 5678 erreichbar" in result.stdout
    assert "compose up -d" in docker_log.read_text(encoding="utf-8")


def test_check_mode_allows_ports_owned_by_existing_compose_services(tmp_path):
    project, fake_bin, docker_log = bootstrap_fixture(tmp_path)

    result = run_bootstrap(
        project,
        fake_bin,
        docker_log,
        "--check",
        extra_env={"FAKE_SERVICES_RUNNING": "true", "FAKE_PORTS_BUSY": "true"},
    )

    assert result.returncode == 0, result.stderr + result.stdout
    assert "nichts installiert oder gestartet" in result.stdout
