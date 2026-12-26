#!/usr/bin/env bash
# Install beside deploy-vps.sh. This is the forced command for the CI SSH key.
set -euo pipefail
umask 077
export PATH=/usr/local/bin:/usr/bin:/bin
if [[ ! ${SSH_ORIGINAL_COMMAND:-} =~ ^deploy[[:space:]]([0-9a-f]{40})$ ]]; then
    echo "Only deploy <full commit SHA> is allowed." >&2
    exit 1
fi
revision=${BASH_REMATCH[1]}
cd -- "$(dirname -- "$0")"
exec bash ./deploy-vps.sh --revision "$revision"
