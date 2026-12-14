from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts/install.sh"


def test_install_script_has_required_packages():
    text = SCRIPT.read_text(encoding="utf-8")
    assert "docker-ce" in text
    assert "docker-compose-plugin" in text
    assert "nvm install 24" in text
    assert "apt-get install -y tailscale" in text
    assert "apt-get install -y ca-certificates curl gnupg git python3 ruby" in text


def test_install_script_does_not_create_secrets():
    text = SCRIPT.read_text(encoding="utf-8").lower()
    assert "api_key" not in text
    assert "bot_token" not in text
    assert "docker compose up" not in text
    assert "tailscale up" not in text


def test_install_script_disables_started_services():
    text = SCRIPT.read_text(encoding="utf-8")
    assert "systemctl disable --now docker containerd tailscaled" in text
