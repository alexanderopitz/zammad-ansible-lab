# Offsite backup

A backup on the same server does not survive the loss of that server. This feature uploads the newest backup every night with [restic](https://restic.net). restic encrypts it **before** it leaves the server, so the storage provider sees neither tickets nor file names.

It is off by default. The lab tests it with a small S3 server, not with a commercial provider, so try the restore with yours before you rely on it.

## Set it up

1. **Create the storage.** Any S3-compatible bucket at another location works. Use credentials that can access this bucket only.
2. **Generate a password**, for example with `openssl rand -base64 32`.
3. **Store the password in your password manager.** Without it the backups are worthless, and nobody can recover it. GitHub does not show a saved secret again.
4. **Add these secrets** to the GitHub environments `live` and `drill`:

   | Secret | Example |
   | --- | --- |
   | `ZAMMAD_OFFSITE_REPOSITORY` | `s3:https://s3.example.com/my-bucket/zammad-live` |
   | `ZAMMAD_OFFSITE_PASSWORD` | the generated password |
   | `ZAMMAD_OFFSITE_ACCESS_KEY` | access key of the bucket |
   | `ZAMMAD_OFFSITE_SECRET_KEY` | secret key of the bucket |

   In `drill`, use a second access key that can only read.
5. **Switch it on** with `zammad_offsite_enabled: true` in `inventory/group_vars/zammad_live/main.yml`, then run the workflow **Deploy** for `live`. It creates the repository.
6. **Upload a first backup** with `ansible-playbook playbooks/backup.yml -e target=zammad_live`.
7. **Test the offsite copy every week**: set the repository variable `DRILL_FROM` to `offsite`.

If you run Ansible by hand, export the four values as environment variables first. The playbook stops if the repository or the password is missing, so a forgotten variable cannot switch the backup off.

For a storage type other than S3, set the variables restic needs in `zammad_offsite_env`. The [restic documentation](https://restic.readthedocs.io/en/stable/030_preparing_a_new_repo.html) lists them.

## How it works

| Step | Unit or command |
| --- | --- |
| Nightly backup on the server | `zammad-backup.timer` |
| Upload after a successful backup | `zammad-offsite.service` |
| Weekly restore of the offsite copy | workflow **Restore drill** with `DRILL_FROM=offsite` |

- The upload runs separately. If the storage is unreachable, the local backup is still valid and updates still have their rollback. The upload is retried twice.
- Backups made before an update are not uploaded on their own. The next nightly run uploads the newest backup.
- By default 14 daily, 8 weekly and 6 monthly backups are kept.
- With `drill_from=offsite` the drill never contacts the live server. It proves that you can recover without it. It fails if the newest copy is older than 26 hours.

## Recover after the loss of the server

Prepare a new server as described in [setup.md](setup.md), point `ZAMMAD_LIVE_HOST` to it, and export the four offsite values. Then run:

```bash
ansible-playbook playbooks/restore.yml -e target=zammad_live \
  -e backup_from=offsite -e backup_id=latest -e confirm=zammad-live
```

This installs Docker, downloads the backup, and starts the release that created it. Keep the inventory name `zammad-live`, because the backups are stored under that name.

## Protect the copy from attackers

Someone with root access to the live server can read the storage credentials and delete the offsite copy as well. To prevent that, use storage that does not allow deletion, such as a bucket with object lock or a `rest-server` in append-only mode. Then set `zammad_offsite_prune: false` and delete old snapshots from another machine.

## Limits

- The backups are compressed files, so restic finds little to deduplicate. Expect each daily backup to need about its full size in storage.
- Old local backups are not uploaded later. If an upload fails for a whole night, that day is missing offsite.
