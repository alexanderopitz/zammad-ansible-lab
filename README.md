# Zammad as Code

[![CI](https://github.com/alexanderopitz/zammad-ansible-lab/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/alexanderopitz/zammad-ansible-lab/actions/workflows/ci.yml)
[![End-to-end](https://github.com/alexanderopitz/zammad-ansible-lab/actions/workflows/end-to-end.yml/badge.svg?branch=main)](https://github.com/alexanderopitz/zammad-ansible-lab/actions/workflows/end-to-end.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Run [Zammad](https://zammad.org) on a test and a live server with Ansible. New releases are installed on test first and reach live only after an update rehearsal with real data. A weekly drill proves that the backups can be restored.

You can try all of it on your own computer. The included lab simulates both servers with Docker.

![Terminal recording: an update of the live server fails a check, and Ansible restores the old release with all records](docs/images/rollback.gif)

*A real update in the lab with a check that fails on purpose. Ansible brings back the old release, and no ticket is lost. Pauses are shortened, the original takes about 100 seconds.*

```mermaid
flowchart LR
  R[New Zammad release] --> T[Update test]
  T --> D[Restore live backup<br>and rehearse the update]
  D --> L[Back up and update live]
  L -->|check fails| B[Roll back]
  T -->|check fails| X[Stop and block release]
  D -->|check fails| Y[Stop, live untouched]
```

## What it does

| Topic | How it works |
| --- | --- |
| **Updates** | GitHub Actions looks for a new release four nights a week and promotes it from test to live. |
| **Rollback** | Every update starts with a backup. Users see a maintenance page until all checks have passed. If one fails, the old release and all data come back automatically. |
| **Restore drill** | The newest live backup is restored in an isolated stack every week. Record counts and every attachment checksum are verified. |
| **Groups and roles** | Described in Git and applied through the Zammad API, to test first and then to live. |
| **Backups** | A systemd timer creates one per night, with checksums and a manifest. |
| **Offsite copy** | Optionally, restic encrypts each nightly backup and uploads it to another location. The drill can test that copy without the live server. |
| **No secrets in Git** | Database passwords are generated on the server. Host names and SSH keys come from GitHub secrets. |

It deploys the [official Zammad Docker stack](https://github.com/zammad/zammad-docker-compose), pinned by version and checksum, so live receives the same file that was tested.

During an update, users see a maintenance page. It disappears only after all checks have passed:

![Maintenance page with the text: We will be right back](docs/images/maintenance.png)

## Try it in the lab

You need Docker with about 6 GB of free memory, 15 GB of disk space, and Bash (on Windows: Git Bash).

```bash
git clone https://github.com/alexanderopitz/zammad-ansible-lab.git
cd zammad-ansible-lab
bash lab/lab.sh up           # build and start a control node and two simulated servers
```

**See the rollback from the recording.** This takes about five minutes, including the installation:

```bash
bash lab/demo.sh prepare     # install Zammad on live and create a demo ticket
bash lab/demo.sh             # run an update that fails, and watch the rollback
```

**Or run the whole life cycle** in a fresh lab, about eight minutes:

```bash
bash lab/e2e.sh
```

The end-to-end test installs an older release, creates a ticket, updates test, rehearses the update with the live backup, forces a failing update to show the rollback, and then updates live.

Afterwards, open test at <http://localhost:18081> and live at <http://localhost:18082>. Log in as `admin@example.com`. The random password is shown in the output of the task "Show the login and the ticket".

![Demo ticket in Zammad with the text: This ticket must survive updates, rollbacks and restores](docs/images/ticket.png)

Run single playbooks like this:

```bash
bash lab/lab.sh play playbooks/backup.yml -e target=zammad_live
bash lab/lab.sh play playbooks/restore-drill.yml
```

Delete the lab and its data with `bash lab/lab.sh down`.

The servers run Ubuntu 24.04. To try Debian instead, start a fresh lab with `LAB_OS=debian:13 bash lab/lab.sh up` or `LAB_OS=debian:12 bash lab/lab.sh up`. CI runs the end-to-end test on all three, and every week with the newest Zammad release.

> [!WARNING]
> The lab servers are privileged containers. Use them on your own computer only.

## Use it on real servers

You need two servers with Debian 12/13 or Ubuntu 24.04, SSH access with sudo, and a reverse proxy for TLS. Plan at least 8 GB of memory for test, because the drill runs next to the test system.

**Operate from a private copy of this repository.** Workflow logs show details of your systems. [docs/setup.md](docs/setup.md) explains the setup step by step.

## Playbooks

| Command | Purpose |
| --- | --- |
| `ansible-playbook playbooks/deploy.yml -e target=zammad_test` | Install, configure or update |
| `ansible-playbook playbooks/configure.yml -e target=zammad_test` | Apply groups and roles |
| `ansible-playbook playbooks/smoke-test.yml -e target=zammad_live` | Check a running system |
| `ansible-playbook playbooks/backup.yml -e target=zammad_live` | Create a backup now |
| `ansible-playbook playbooks/restore-drill.yml` | Test the newest live backup |
| `ansible-playbook playbooks/restore.yml -e target=...` | **Replace all data** with a backup |

There is no default target, so a forgotten option cannot hit live.

## Repository layout

```text
inventory/      hosts and the desired release of each environment
config/         groups and roles in Zammad
playbooks/      entry points
roles/          docker, zammad, zammad_settings, restore_drill
scripts/        release selection for the pipeline
lab/            simulated servers and the end-to-end test
.github/        CI, update, deploy, configure and restore drill workflows
```

## Learn more

- [Architecture](docs/architecture.md): how the parts work and why they were built this way
- [Setup](docs/setup.md): servers, GitHub environments and secrets
- [Groups and roles](docs/configuration.md): manage Zammad settings in Git
- [Offsite backup](docs/offsite-backup.md): encrypted copies at another location
- [Operations](docs/operations.md): failed updates, restores and known limits
- [Exercises](docs/exercises.md): learn Ansible and pipelines with this project
- [Contributing](CONTRIBUTING.md): check a change, and how the project is maintained

This is a community project and not affiliated with Zammad GmbH. Licensed under the [MIT License](LICENSE).

## How this was built

Most of the code was written with the help of AI assistants. I defined the requirements, made the architecture decisions, tested the result and reviewed parts of the code.

- **Automated tests:** the full life cycle with update, rollback and restore, in the Docker lab on Ubuntu 24.04, Debian 12 and Debian 13
- **Tested by hand:** in the lab on my own PC
- **Not tested:** production use

Found a mistake? Please open an issue.
