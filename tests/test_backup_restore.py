import shutil
import subprocess
from pathlib import Path


ROOT = Path(__file__).parents[1]


def project_fixture(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    (project / "scripts").mkdir(parents=True)
    shutil.copy(ROOT / "scripts/backup.sh", project / "scripts/backup.sh")
    shutil.copy(ROOT / "scripts/restore.sh", project / "scripts/restore.sh")
    (project / "workflows").mkdir()
    (project / "workflows/example.json").write_text('{"v": 1}\n', encoding="utf-8")
    (project / "memory/example").mkdir(parents=True)
    (project / "memory/example/topic.md").write_text("Demo: Ä\n", encoding="utf-8")
    (project / "memory/private.sqlite3").write_bytes(b"database")
    return project


def run_script(project: Path, script: str, *args: str):
    return subprocess.run(
        ["bash", str(project / "scripts" / script), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_backup_copies_workflows_and_memory_and_protects_existing_target(tmp_path):
    project = project_fixture(tmp_path)
    destination = tmp_path / "backup"

    created = run_script(project, "backup.sh", str(destination))
    assert created.returncode == 0
    assert (destination / "workflows/example.json").read_text(encoding="utf-8") == (
        '{"v": 1}\n'
    )
    assert (destination / "memory/example/topic.md").read_text(encoding="utf-8") == (
        "Demo: Ä\n"
    )
    assert (destination / "memory/private.sqlite3").read_bytes() == b"database"

    blocked = run_script(project, "backup.sh", str(destination))
    assert blocked.returncode == 1
    assert "existiert bereits" in blocked.stderr


def test_restore_dry_run_changes_nothing_and_force_restores_data(tmp_path):
    project = project_fixture(tmp_path)
    backup = tmp_path / "backup"
    assert run_script(project, "backup.sh", str(backup)).returncode == 0
    (project / "workflows/example.json").write_text('{"v": 2}\n', encoding="utf-8")
    (project / "memory").rename(project / "memory-before-restore")

    preview = run_script(project, "restore.sh", str(backup), "--dry-run")
    assert preview.returncode == 0
    assert (project / "workflows/example.json").read_text(encoding="utf-8") == (
        '{"v": 2}\n'
    )
    assert not (project / "memory").exists()

    refused = run_script(project, "restore.sh", str(backup))
    assert refused.returncode == 1
    assert (project / "workflows/example.json").read_text(encoding="utf-8") == (
        '{"v": 2}\n'
    )

    restored = run_script(project, "restore.sh", str(backup), "--force")
    assert restored.returncode == 0
    assert (project / "workflows/example.json").read_text(encoding="utf-8") == (
        '{"v": 1}\n'
    )
    assert (project / "memory/private.sqlite3").read_bytes() == b"database"


def test_backup_refuses_to_replace_project_data_even_with_force(tmp_path):
    project = project_fixture(tmp_path)

    result = run_script(
        project,
        "backup.sh",
        str(project / "workflows"),
        "--force",
    )

    assert result.returncode == 1
    assert (project / "workflows/example.json").read_text(encoding="utf-8") == (
        '{"v": 1}\n'
    )


def test_restore_refuses_active_memory_as_backup_source(tmp_path):
    project = project_fixture(tmp_path)

    result = run_script(project, "restore.sh", str(project / "memory"))

    assert result.returncode == 1
    assert (project / "memory/example/topic.md").read_text(encoding="utf-8") == (
        "Demo: Ä\n"
    )
