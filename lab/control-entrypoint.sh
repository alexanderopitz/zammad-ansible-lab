#!/usr/bin/env bash
# Creates a throwaway SSH key, restic password and S3 key for the lab. They only exist in the lab's volumes.
set -euo pipefail
mkdir -p ~/.ssh
if [ ! -f /keys/lab ]; then
  ssh-keygen -q -t ed25519 -N '' -C lab -f /keys/lab
fi
if [ ! -f /keys/restic-password ]; then
  (umask 077; head -c 24 /dev/urandom | base64 > /keys/restic-password)
fi
if [ ! -f /keys/s3-secret-key ]; then
  (umask 077; head -c 24 /dev/urandom | base64 | tr '+/' 'ab' > /keys/s3-secret-key)
fi
chmod 644 /keys/lab.pub
cat > ~/.ssh/config <<'CONFIG'
Host *
  IdentityFile /keys/lab
  StrictHostKeyChecking accept-new
CONFIG
git config --global --add safe.directory /work
exec "$@"
