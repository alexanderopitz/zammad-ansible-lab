#!/usr/bin/env bash
# Shows a failing update and its rollback on the lab server "live".
# Start the lab first: bash lab/lab.sh up && bash lab/demo.sh prepare
set -euo pipefail
cd "$(dirname "$0")/.."

OLD=v17.7.1
OLD_SHA256=da594a8cad83a21ba9f2c27ddb40290b707cf52ac0de2f7dff45ecfc34265d60
NEW=v17.7.2
NEW_SHA256=e6a403b2c4faa4f333c3ed7a97179c155bbf565d4bf1d35dcee9e667ac84fbba

say() { printf '\n\033[1;36m# %s\033[0m\n' "$1"; }
on_live() { bash lab/lab.sh exec ssh zammad-live -l ansible sudo "$@"; }
deploy() { # RELEASE SHA256 [ARGS...]
  # Show only tasks that change something or fail.
  bash lab/lab.sh exec env ANSIBLE_DISPLAY_OK_HOSTS=no ANSIBLE_DISPLAY_SKIPPED_HOSTS=no \
    ansible-playbook playbooks/deploy.yml -e target=zammad_live \
    -e "zammad_release=$1" -e "zammad_release_sha256=$2" "${@:3}" |
    grep --line-buffered -vE '^included: |^$'
}
status() {
  echo "Release: $(on_live cat /opt/zammad/.deployed-release)"
  echo "Records: $(on_live zammad-counts)"
}

if [ "${1:-}" = prepare ]; then
  deploy "$OLD" "$OLD_SHA256"
  bash lab/lab.sh play lab/seed.yml
  exit 0
fi

say "Live before the update"
status
say "Update to $NEW, with a check that fails on purpose"
deploy "$NEW" "$NEW_SHA256" -e zammad_acceptance_command=false || true
say "Live after the rollback"
status
