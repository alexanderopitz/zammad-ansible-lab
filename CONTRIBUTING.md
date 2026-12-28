# Contributing

Bug reports, ideas and pull requests are welcome. For security problems, follow [SECURITY.md](SECURITY.md) instead of opening an issue.

## Check a change

Everything runs in the lab, so you only need Docker and Bash:

```bash
bash lab/lab.sh up
bash lab/lab.sh exec ansible-lint
bash lab/lab.sh exec yamllint --strict .
bash lab/lab.sh exec bash -c 'shellcheck scripts/*.sh lab/*.sh'
bash lab/lab.sh exec python -m unittest discover -s tests
bash lab/e2e.sh              # needs a fresh lab
```

CI runs the same checks and repeats the end-to-end test on every supported system. Never commit real host names, addresses, tickets or credentials.

## Maintenance

Most of the upkeep runs by itself:

| What | When | What you do |
| --- | --- | --- |
| Dependabot updates actions, Python packages and the lab's images | weekly, releases must be 7 days old | Read the changes, merge if CI is green |
| **End-to-end** tests the newest Zammad release on every system | Sunday | Nothing, unless it fails |
| CodeQL, Dependabot alerts and secret scanning | weekly and on each push | Look at the tab "Security and quality" when GitHub reports something |

GitHub sends an email when a scheduled workflow fails. It also switches scheduled workflows off after 60 days without activity in a public repository, and tells you before it does.

### The weekly test failed

1. Open the run. Its log shows the Zammad release and the failed step.
2. If all systems fail at the same step, read the [release notes of Zammad's Docker stack](https://github.com/zammad/zammad-docker-compose/releases).
3. Repeat it in a fresh lab. `python3 scripts/release.py newest` prints the release and its checksum:

   ```bash
   LAB_NEW=v0.0.0 LAB_NEW_SHA256=<checksum> bash lab/e2e.sh
   ```

### Update by hand

Dependabot does not know these places:

- `requirements.yml`: the Ansible collections. Set the commit and the version in the comment.
- `lab/releases.sh`: the Zammad releases of the lab. Move them forward from time to time.
- `.github/workflows/ci.yml`: the version of gitleaks.
- `lab/lab.sh`, `lab/node.Dockerfile` and `.github/workflows/end-to-end.yml`: the supported operating systems.

### Publish a release

1. Wait until CI is green on `main`.
2. Choose the number: a new major version if operators must change something, a minor version for features, otherwise a patch version.
3. Run `gh release create v0.0.0 --generate-notes`, and name breaking changes at the top of the notes.
