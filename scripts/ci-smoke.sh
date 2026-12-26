#!/usr/bin/env bash
# Exercise the current checkout with disposable credentials and an isolated database.
set -euo pipefail
umask 077
repo=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d)
cd "$work"
instance=$(python3 -c 'import hashlib, os; print(hashlib.sha256(os.fsencode(os.path.abspath("faceit-lobby"))).hexdigest()[:12])')
name="faceit-lobby-$instance"
cleanup() {
    if [[ $(docker inspect --format '{{index .Config.Labels "org.faceit-lobby.installation"}}' "$name" 2>/dev/null || true) == "$instance" ]]; then
        docker rm -f "$name" >/dev/null
    fi
    cd "$repo"
    rm -rf -- "$work"
}
trap cleanup EXIT
bash "$repo/scripts/deploy-vps.sh"
python3 - <<'PY'
from pathlib import Path
import base64, secrets
path = Path("faceit-lobby/.env")
values = {
    "TWITCH_EXTENSION_SECRET": base64.b64encode(secrets.token_bytes(32)).decode(),
    "FACEIT_API_KEY": "local-smoke-test",
    "FACEIT_LOBBY_CORS_ORIGINS": "http://127.0.0.1:5173",
}
text = path.read_text()
for key, value in values.items():
    text = text.replace(key + "=", key + "=" + value)
path.write_text(text)
PY
bash "$repo/scripts/deploy-vps.sh" --source "$repo"
bash "$repo/scripts/deploy-vps.sh" --check
