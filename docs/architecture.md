# Architecture

## One playbook for install, configuration and updates

`inventory/group_vars/zammad_<env>/release.yml` holds the desired release and the SHA-256 checksum of its Compose file. `playbooks/deploy.yml` compares it with `/opt/zammad/.deployed-release` on the server:

| Server state | Action |
| --- | --- |
| Nothing installed | Install |
| Same release | Apply configuration changes |
| Older release | Update with backup, checks and rollback |
| Newer release | Refuse, because database migrations cannot be undone |

## Update

1. Download the new Compose file, verify its checksum, and pull the images. Zammad keeps running.
2. Stop if the PostgreSQL major version changes, because the data volume would need a manual migration.
3. Stop the application, show the maintenance page, and create a backup.
4. Start the new release behind the maintenance page. Zammad runs its database migrations.
5. Check the web interface, the running services, the record counts, and your optional `zammad_acceptance_command`. If anything fails, restore the old release together with the backup.
6. Open Zammad: remove the maintenance page and start the scheduler. Then ask Zammad for its own health.

Until step 6, users cannot reach Zammad, and the scheduler, which fetches email, does not run. **A rollback in this phase loses nothing**, because nothing can arrive. Email waits in the mailbox, and requests from other systems receive status 503.

Zammad's health check needs the scheduler, so it can only run after opening. If it finds a problem then, the setting `zammad_rollback_after_opening` decides:

| System | Setting | Result |
| --- | --- | --- |
| test | `true` | Rolls back, because its tickets are disposable |
| live | `false` | Keeps the new release and fails the job, so that you can decide |

A restore uses the same maintenance page and the same order.

An interrupted run leaves `/opt/zammad/.update-in-progress` behind. The playbook then refuses to continue until you restore, because the state of the database is unknown.

## Pipeline

| Job | GitHub environment | Result on failure |
| --- | --- | --- |
| `plan` | none | Nothing is deployed |
| `test` | `test` | Test rolls back, the release is blocked |
| `rehearse` | `drill` | Live stays untouched, the next run tries again |
| `live` | `live` | Live rolls back, or stays on the new release if it was already open. The release is blocked |

After each successful deployment the pipeline commits the new release to Git. Git therefore shows what is installed. Blocked releases are listed in `inventory/blocked-releases.txt`, which prevents the same failing update every night.

A release must be at least two days old before it is considered. Upstream then has time to withdraw a broken one.

## Backup

The upstream backup script creates the database dump and the file archive. A wrapper adds what a trustworthy restore needs:

- a manifest with the release and the record counts before and after the dump
- checksums for every file
- a rename at the very end, so an incomplete backup is never visible
- retention that always keeps the newest backups, even if the timer has not run for weeks

## Restore drill

The drill streams the newest live backup, or downloads the [offsite copy](offsite-backup.md), to the test server and restores it into a second, temporary stack. The restored copy contains real mailbox credentials, so two measures keep it quiet:

- The Docker network is internal and has no route to the outside.
- The scheduler, which sends and fetches email, is never started.

The drill passes only if the checksums match, the record counts fall into the range of the manifest, all migrations ran, and every attachment matches its checksum. It also fails if the newest backup is older than 26 hours, which reveals a broken backup timer. The stack and the data are deleted at the end, even after a failure.

## Decisions

| Decision | Reason |
| --- | --- |
| Official Compose stack instead of own templates | Upstream maintains compatible versions of all services. |
| Passwords generated on the server | Nothing to leak or rotate in Git. Dumps do not contain them, so a restore works on a new server. |
| Elasticsearch and Redis data discarded on restore | Both are derived data and might not start after a version downgrade. |
| restic password chosen by you, not generated on the server | It must survive the loss of the server. |
| Web port bound to loopback | Ports published by Docker bypass ufw. The reverse proxy is the only entrance. |
| Live health warnings do not trigger a rollback | An unreachable mailbox is not caused by the update. The test system is strict instead. |
