# Operations

## An update failed

The job message names the failed step and the backup. Usually the old release is already running again.

1. Read the log of the failed job and the [Zammad release notes](https://zammad.com/en/releases).
2. Fix the cause, or wait for the next release.
3. To try the same release again, delete its line from `inventory/blocked-releases.txt`.

### Live is open on the new release, but the job failed

The update passed all checks behind the maintenance page, and a problem appeared after opening. There was no automatic rollback, because it would delete tickets that have arrived since. You can:

- **Keep the new release.** Fix the problem, then record the release in Git, because the pipeline did not. Remove its line from `inventory/blocked-releases.txt` as well.

  ```bash
  python3 scripts/release.py set live v0.0.0 <checksum>   # values from release.yml of test
  ```

- **Go back.** Run `restore.yml` with the backup named in the message. Tickets created since the update are lost.

### The rollback failed

If the rollback failed as well, `/opt/zammad/.update-in-progress` contains the ID of the backup. Fix the cause and restore that backup.

## Restore a system

This replaces **all** data on the target. Tickets created after the backup are lost.

```bash
ansible-playbook playbooks/restore.yml -e target=zammad_live \
  -e backup_id=20260131T023000Z -e confirm=zammad-live
```

`backup_id=latest` selects the newest backup. The restore also installs the release that created the backup. Run `deploy.yml` afterwards to update again.

### After the loss of a server

With an offsite copy, follow [offsite-backup.md](offsite-backup.md#recover-after-the-loss-of-the-server). If you have the backup directory from another source:

1. Prepare a new server as described in [setup.md](setup.md).
2. Copy the backup directory to `/var/backups/zammad/<backup ID>` on the new server.
3. Run `restore.yml`. It also installs Docker.

## Store backups elsewhere

Without further setup, backups stay on the server that created them, and you lose them together with it. **Set up the encrypted [offsite backup](offsite-backup.md) before you go live.**

## Upgrade PostgreSQL to a new major version

The playbook stops before such an update, because PostgreSQL cannot read the files of another major version. Follow the instructions in the [upstream release](https://github.com/zammad/zammad-docker-compose/releases). In short: create a backup, delete the database volume, and restore into the new version. Practise it in the lab first.

## Useful commands on a server

```bash
sudo zammad-backup                            # create a backup
sudo zammad-counts                            # count tickets, articles, users, attachments
systemctl list-timers zammad-backup.timer     # next backup
journalctl -u zammad-backup                   # log of the nightly backups
journalctl -u zammad-offsite                  # log of the offsite uploads
sudo sh -c 'cd /opt/zammad && docker compose logs --tail 100'
```

## Known limits

- **Downtime.** Users see the maintenance page during the backup, the migrations and the checks. Large databases take longer.
- **Short gaps.** When the maintenance page appears and disappears, the port does not answer for a few seconds.
- **Incoming webhooks.** Other systems receive status 503 during an update. Check that they try again.
- **Live data on test.** The drill copies the live backup to the test server for a while. Protect that server like the live one and check your data protection rules.
- **Busy systems.** The nightly backup fails if an attachment changes while it is being archived. The timer tries again after ten minutes, up to three times.
- **Several networks.** The drill isolates the default Compose network. Upstream has announced additional networks for Zammad 7.5, so review `roles/restore_drill/templates/docker-compose.override.yml.j2` for that release.
- **Search after a restore.** Zammad rebuilds the search index in the background after a restore or rollback. Until that is done, searches miss tickets. The tickets themselves are complete.
