#!/usr/bin/env bash
# Creates a throwaway SSH key and restic password for the lab. They only exist in the lab's volumes.
set -euo pipefail
mkdir -p ~/.ssh
if [ ! -f /keys/lab ]; then
  ssh-keygen -q -t ed25519 -N '' -C lab -f /keys/lab
fi
if [ ! -f /keys/restic-password ]; then
  (umask 077; head -c 24 /dev/urandom | base64 > /keys/restic-password)
fi
chmod 644 /keys/lab.pub
cat > ~/.ssh/config <<'CONFIG'
Host *
  IdentityFile /keys/lab
  StrictHostKeyChecking accept-new
CONFIG
git config --global --add safe.directory /work
exec "$@"
