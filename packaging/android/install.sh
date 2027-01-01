#!/data/data/com.termux/files/usr/bin/bash
# Installs the bot in Termux on Android. Run it in the unpacked folder: bash install.sh
set -euo pipefail
cd "$(dirname "$0")"

if [[ "${PREFIX:-}" != *com.termux* ]]; then
    echo "Run this inside the Termux app." >&2
    exit 1
fi
# Pillow draws the pictures. PyPI has no build for Android, but Termux does.
pkg install -y python python-pillow
pip install --upgrade ./*.whl

myteamstat init
myteamstat service install
