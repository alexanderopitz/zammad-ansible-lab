#!/usr/bin/env bash
# Commits the recorded state of the environments. Usage: commit-state.sh MESSAGE
set -euo pipefail
git add inventory
if git diff --cached --quiet; then
  echo "Nothing to commit"
  exit 0
fi
git -c user.name="github-actions[bot]" \
  -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
  commit --message "$1"
git pull --rebase
git push
