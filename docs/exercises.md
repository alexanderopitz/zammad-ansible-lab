# Exercises

Work in the lab. Start it with `bash lab/lab.sh up` and run `bash lab/e2e.sh` once.

## Ansible

1. **Idempotence.** Run `bash lab/lab.sh play playbooks/deploy.yml -e target=zammad_test` twice. Why does the second run report no changes? Which tasks need `changed_when` for that?
2. **Drift.** Log in with `docker compose -f lab/docker-compose.yml exec zammad-test bash` and change a line in `/opt/zammad/docker-compose.override.yml`. Run the playbook with `--diff`. What happens?
3. **Variables.** Set `zammad_timezone` for test only. Where does the value belong, and which group wins if it is set twice?
4. **Error handling.** Read `block`, `rescue` and `always` in `roles/zammad/tasks/update.yml` and `roles/restore_drill/tasks/main.yml`. Why does one use `rescue` and the other `always`?
5. **New role.** Write a role that installs Caddy as a reverse proxy in front of Zammad.

6. **Settings as code.** Run `playbooks/configure.yml` with `-e target=zammad_test -e config_dir=/work/lab/config`, change the note of a group in the browser, and run it again with `--check --diff`. Then add support for another object type to `roles/zammad_settings/library/zammad_object.py`.

## Backup and restore

1. **Break a backup.** Change one byte in a file below `/var/backups/zammad` on `zammad-live` and run the drill. Which check notices it?
2. **Real restore.** Create a backup, add another ticket with `lab/seed.yml`, and restore the backup. Which ticket is gone?
3. **Recovery time.** Read `restore_seconds` in `artifacts/restore-drill.json`. How would it grow with 100 GB of attachments?

4. **Total loss.** Stop `zammad-live` with `docker compose -f lab/docker-compose.yml stop zammad-live` and run the drill with `-e drill_from=offsite`. Why does it still work?

5. **Maintenance page.** Open live in the browser and run an update with `-e zammad_acceptance_command=false`. When does the page appear, and why does the scheduler start last?

## Pipelines

1. **Promotion.** Follow the outputs of the job `plan` in `.github/workflows/update.yml`. When does `rehearse` run although `test` was skipped?
2. **Gate.** Add a required reviewer to the environment `live`. What happens to the job?
3. **Notification.** Add a step that reports a failed drill to a chat of your choice, without putting the webhook address into Git.
