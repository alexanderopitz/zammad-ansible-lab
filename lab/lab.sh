#!/usr/bin/env bash
# Controls the lab.
#   lab.sh up               build and start the control node and the two servers
#   lab.sh play ARGS...     run ansible-playbook on the control node
#   lab.sh exec COMMAND...  run any command on the control node
#   lab.sh down             delete the lab including all its data
# LAB_OS selects the system of the servers: ubuntu:24.04 (default), debian:12 or debian:13
set -euo pipefail
cd "$(dirname "$0")"
# Git Bash on Windows must not rewrite container paths.
export MSYS_NO_PATHCONV=1

command="${1:-help}"
shift || true
case "$command" in
  up)
    docker compose up --build --detach "$@"
    echo "Waiting for SSH..."
    for _ in $(seq 30); do
      if docker compose exec -T control ansible zammad -m ansible.builtin.ping >/dev/null 2>&1; then
        echo "The lab is ready."
        exit 0
      fi
      sleep 2
    done
    docker compose exec -T control ansible zammad -m ansible.builtin.ping
    ;;
  play) docker compose exec -T control ansible-playbook "$@" ;;
  exec) docker compose exec -T control "$@" ;;
  down) docker compose down --volumes "$@" ;;
  *) sed -n '2,7s/^# \{0,1\}//p' "$(basename "$0")" ;;
esac
