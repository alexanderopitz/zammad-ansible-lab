#!/usr/bin/env bash
# Proves the whole life cycle on the lab servers. Needs a fresh lab: lab/lab.sh up
set -euo pipefail
cd "$(dirname "$0")/.."

. lab/releases.sh

step() { printf '\n=== %s (%ss)\n' "$1" "$SECONDS"; }
fail() { echo "FAILED: $1"; exit 1; }
play() { bash lab/lab.sh play "$@"; }
deploy() { # TARGET RELEASE SHA256 [ARGS...]
  play playbooks/deploy.yml -e "target=$1" -e "zammad_release=$2" -e "zammad_release_sha256=$3" "${@:4}"
}
on() { # SERVER COMMAND...
  bash lab/lab.sh exec ssh "$1" -l ansible sudo "${@:2}"
}
expect_live() { # RELEASE
  [ "$(on zammad-live cat /opt/zammad/.deployed-release)" = "$1" ] || fail "live is not on $1"
  [ "$(on zammad-live zammad-counts)" = "$counts" ] || fail "the data on live changed"
}

test_track() {
  step "Test: update to $NEW"
  deploy zammad_test "$NEW" "$NEW_SHA256"

  step "Test: apply groups and roles, a second run must change nothing"
  configure=(playbooks/configure.yml -e target=zammad_test -e config_dir=/work/lab/config --diff)
  play "${configure[@]}"
  output="$(play "${configure[@]}")"
  echo "$output"
  [[ "$output" == *"changed=0 "* ]] || fail "the settings are not idempotent"

  step "Test: restore the offsite copy and rehearse the update"
  play playbooks/restore-drill.yml -e drill_from=offsite -e "backup_id=$backup" \
    -e "restore_drill_update_to=$NEW" -e "restore_drill_update_to_sha256=$NEW_SHA256"

  step "Test: the drill must reject a damaged backup"
  if play playbooks/restore-drill.yml -e "backup_id=$damaged"; then
    fail "the drill accepted a damaged backup"
  fi
  on zammad-live rm -r "/var/backups/zammad/$damaged"
  if on zammad-test test -e /opt/zammad-drill; then fail "the drill left live data behind"; fi
}

live_track() {
  step "Live: a failing update must stay closed to users and roll back"
  # Leaves a file behind if users are locked out and no email is fetched, then fails.
  # shellcheck disable=SC2016 # expanded on the server
  acceptance='test "$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8080)" = 503'
  acceptance+=' && ! docker compose ps --services --status running | grep -q scheduler'
  acceptance+=' && touch /root/was-closed; false'
  if deploy zammad_live "$NEW" "$NEW_SHA256" -e "{\"zammad_acceptance_command\": ${acceptance@Q}}"; then
    fail "the update should have failed"
  fi
  on zammad-live rm /root/was-closed || fail "Zammad was open during the checks"
  expect_live "$OLD"

  step "Live: update to $NEW"
  deploy zammad_live "$NEW" "$NEW_SHA256"
  expect_live "$NEW"

  step "Live: a second run must change nothing"
  output="$(deploy zammad_live "$NEW" "$NEW_SHA256")"
  echo "$output"
  [[ "$output" == *"changed=0 "* ]] || fail "the playbook is not idempotent"

  step "Live: lose the local backup and restore the offsite copy"
  on zammad-live rm -r "/var/backups/zammad/$backup"
  play lab/seed.yml -e target=zammad_live
  play playbooks/restore.yml -e target=zammad_live -e backup_from=offsite -e "backup_id=$backup" -e confirm=zammad-live
  expect_live "$OLD"
}

step "Install $OLD on both servers"
deploy zammad "$OLD" "$OLD_SHA256"

step "Create a ticket on both servers and back up live"
play lab/seed.yml -e target=zammad
backup="$(on zammad-live zammad-backup | tail -n 1)"
on zammad-live zammad-offsite push
[ "$(on zammad-live curl -s -o /dev/null -w "%{http_code}" http://offsite:7070/zammad-backups)" = 403 ] ||
  fail "the offsite storage is open without credentials"
counts="$(on zammad-live zammad-counts)"
echo "Backup $backup: $counts"
# Prepared here, because the live track deletes the original at some point.
damaged=20000101T000000Z
on zammad-live cp -a "/var/backups/zammad/$backup" "/var/backups/zammad/$damaged"
on zammad-live truncate -s -1 "/var/backups/zammad/$damaged/manifest.json"

step "Continue on both servers in parallel"
logs="$(mktemp -d)"
trap 'rm -rf "$logs"' EXIT
(test_track) >"$logs/test" 2>&1 & test_pid=$!
(live_track) >"$logs/live" 2>&1 & live_pid=$!
result=0
wait "$test_pid" || result=1
wait "$live_pid" || result=1
cat "$logs/test" "$logs/live"
[ "$result" = 0 ] || fail "see the output above"

step "Passed"
