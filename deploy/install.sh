#!/usr/bin/env bash
# Installs the bot as a service that starts with the computer, before login.
# Safe to run again after moving the project or updating the code.
set -euo pipefail

project="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
unit_dir="$HOME/.config/systemd/user"
cd "$project"

if [[ ! -f .env ]]; then
    echo "Create .env first: cp .env.example .env, then fill it in." >&2
    exit 1
fi
chmod 600 .env   # it holds your tokens

[[ -x .venv/bin/python ]] || python3 -m venv .venv
.venv/bin/pip install --quiet -e .

mkdir -p "$unit_dir"
template="$(<deploy/myteamstat.service)"
printf '%s\n' "${template//@PROJECT_DIR@/"$project"}" > "$unit_dir/myteamstat.service"

# Without lingering, user services only run while you are logged in
loginctl enable-linger "$(id -un)"
systemctl --user daemon-reload
systemctl --user enable myteamstat
systemctl --user restart myteamstat
systemctl --user --no-pager --lines=0 status myteamstat
