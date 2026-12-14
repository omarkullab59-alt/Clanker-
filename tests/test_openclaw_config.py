import json
import os
import subprocess
import sys
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts/openclaw_config.py"


def run_generator(*args: str, env: dict[str, str] | None = None):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        env=env if env is not None else os.environ.copy(),
        check=False,
    )


def test_generates_expected_openclaw_json_from_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("LITELLM_MASTER_KEY=test-secret\n", encoding="utf-8")

    result = run_generator("--env-file", str(env_file), env={})

    assert result.returncode == 0
    config = json.loads(result.stdout)
    assert config["models"]["providers"]["litellm"]["baseUrl"] == (
        "http://localhost:4000/v1"
    )
    assert config["models"]["providers"]["litellm"]["models"][0]["id"] == "gemini-free"
    assert config["agents"]["defaults"]["model"]["primary"] == "litellm/gemini-free"
    assert config["models"]["providers"]["litellm"]["apiKey"]["id"] == (
        "LITELLM_MASTER_KEY"
    )
    assert config["gateway"]["port"] == 18789
    assert config["gateway"]["bind"] == "loopback"
    assert config["skills"]["load"]["extraDirs"] == ["./skills"]
    assert "test-secret" not in result.stdout


def test_missing_master_key_returns_clear_error(tmp_path):
    result = run_generator("--env-file", str(tmp_path / "missing.env"), env={})

    assert result.returncode == 1
    assert "LITELLM_MASTER_KEY fehlt" in result.stderr


def test_output_file_requires_force_to_overwrite(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("LITELLM_MASTER_KEY=test-secret\n", encoding="utf-8")
    target = tmp_path / "openclaw.json"
    target.write_text("keep this\n", encoding="utf-8")

    blocked = run_generator(
        "--env-file", str(env_file), "--output", str(target), env={}
    )
    assert blocked.returncode == 1
    assert target.read_text(encoding="utf-8") == "keep this\n"

    forced = run_generator(
        "--env-file",
        str(env_file),
        "--output",
        str(target),
        "--force",
        env={},
    )
    assert forced.returncode == 0
    assert json.loads(target.read_text(encoding="utf-8"))["gateway"]["port"] == 18789
    assert "test-secret" not in target.read_text(encoding="utf-8")
