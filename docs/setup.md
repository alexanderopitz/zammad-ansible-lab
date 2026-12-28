# Setup for real servers

## 1. Create a private copy

Do not run deployments from a public repository. Logs reveal details of your systems, and a self-hosted runner on a public repository can be abused through pull requests.

Create an empty private repository, then push a copy of this one to it.

## 2. Prepare the servers

On both servers, create a user for Ansible and allow it to use sudo without a password. Because this user is effectively root, give it a dedicated SSH key and restrict SSH access by firewall.

```bash
sudo adduser --disabled-password --gecos "" ansible
echo 'ansible ALL=(ALL) NOPASSWD:ALL' | sudo tee /etc/sudoers.d/ansible
```

Point a TLS reverse proxy (Caddy, nginx, Traefik) at `127.0.0.1:8080` on each server. It must forward WebSocket connections and the `Host` header.

If the proxy runs on another machine, set `zammad_bind_address` to a private address of the server and restrict access with a firewall in front of it. ufw does not filter ports published by Docker.

## 3. Create GitHub environments

Create the environments `test`, `drill` and `live`, and add these secrets:

| Secret | test | drill | live |
| --- | :---: | :---: | :---: |
| `SSH_PRIVATE_KEY` | ✓ | ✓ | ✓ |
| `SSH_KNOWN_HOSTS` | ✓ | ✓ | ✓ |
| `ZAMMAD_SSH_USER` | ✓ | ✓ | ✓ |
| `ZAMMAD_TEST_HOST` | ✓ | ✓ | |
| `ZAMMAD_TEST_FQDN` | ✓ | | |
| `ZAMMAD_LIVE_HOST` | | ✓ | ✓ |
| `ZAMMAD_LIVE_FQDN` | | | ✓ |

- Use one key per environment. The `drill` key must work on both servers.
- `SSH_KNOWN_HOSTS` is the output of `ssh-keyscan <host>`. Compare the fingerprints with the server console before you save it.
- To approve live updates by hand, add required reviewers to the environment `live`. A wait timer gives you days to try the release on test. Which protection rules a private repository offers depends on your GitHub plan.
- If `main` is protected, allow GitHub Actions to push to it. The pipeline records deployed releases there.

## 4. Choose a runner

GitHub's own runners work if they can reach the servers by SSH. Otherwise install a self-hosted runner in your network and set the repository variable `DEPLOY_RUNNER` to its label. Drill data passes through the runner's memory but is never written to its disk.

## 5. Install

1. Set the repository variable `DEPLOY_ENABLED` to `true`. All deployment workflows are off without it.
2. Run the workflow **Deploy** for `test`, then for `live`.
3. Open each system at once and create the first administrator. Until then, anyone who can reach the page could do it.
4. Run **Restore drill** once a backup exists.
5. Set up the [offsite backup](offsite-backup.md).

GitHub notifies you by email about failed workflows. Scheduled workflow failures go to the person who last changed the schedule.

## Work without GitHub

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
ansible-galaxy collection install --no-deps -r requirements.yml

export ZAMMAD_TEST_HOST=test.example.com ZAMMAD_TEST_FQDN=test.example.com
ansible-playbook playbooks/deploy.yml -e target=zammad_test
```

All settings are documented in [roles/zammad/defaults/main.yml](../roles/zammad/defaults/main.yml). Set your own values in `inventory/group_vars/`.
