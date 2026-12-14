#!/usr/bin/env bash

# Installiert die lokalen Werkzeuge fuer Clanker auf Ubuntu.
# Das Skript startet keine Dienste, erzeugt keine Secrets und verlangt keine API-Schluessel.
set -euo pipefail

if [[ "${EUID}" -eq 0 ]]; then
  SUDO=""
else
  command -v sudo >/dev/null 2>&1 || {
    echo "sudo wird fuer die Systeminstallation benoetigt." >&2
    exit 1
  }
  SUDO="sudo"
fi

$SUDO apt-get update
$SUDO apt-get install -y ca-certificates curl gnupg git python3 ruby

# Docker-Repository einrichten (offizielle Pakete).
$SUDO install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg |
  $SUDO gpg --dearmor --yes --output /etc/apt/keyrings/docker.gpg
$SUDO chmod a+r /etc/apt/keyrings/docker.gpg

. /etc/os-release
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" |
  $SUDO tee /etc/apt/sources.list.d/docker.list >/dev/null
$SUDO apt-get update
$SUDO apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Tailscale-Repository einrichten und Paket installieren.
curl -fsSL "https://pkgs.tailscale.com/stable/ubuntu/${VERSION_CODENAME}.noarmor.gpg" |
  $SUDO tee /usr/share/keyrings/tailscale-archive-keyring.gpg >/dev/null
curl -fsSL "https://pkgs.tailscale.com/stable/ubuntu/${VERSION_CODENAME}.tailscale-keyring.list" |
  $SUDO tee /etc/apt/sources.list.d/tailscale.list >/dev/null
$SUDO apt-get update
$SUDO apt-get install -y tailscale

# nvm installieren und Node 24 als Standard fuer den aktuellen Benutzer setzen.
export NVM_DIR="${NVM_DIR:-${HOME}/.nvm}"
if [[ ! -s "${NVM_DIR}/nvm.sh" ]]; then
  curl -fsSL https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
fi
. "${NVM_DIR}/nvm.sh"
nvm install 24
nvm alias default 24

# Paketdienste nicht unbeabsichtigt hochfahren; Docker/Tailscale werden erst manuell betrieben.
if command -v systemctl >/dev/null 2>&1; then
  $SUDO systemctl disable --now docker containerd tailscaled >/dev/null 2>&1 || true
fi

echo "Installation abgeschlossen. Docker, Compose, Node 24 und Tailscale sind installiert."
echo "Keine Dienste wurden dauerhaft gestartet und keine Secrets wurden angelegt."

# Optionale Tools (manuell, auf dem Server):
# python3 -m pip install docling
# sudo apt-get install tesseract-ocr
# python3 -m pip install pytesseract ocrmypdf
# python3 -m pip install libretranslate-client
# python3 -m pip install browser-use
# python3 -m pip install open-interpreter
