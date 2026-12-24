# Groups and roles as code

`config/groups.yml` and `config/roles.yml` describe ticket groups and roles. `playbooks/configure.yml` compares them with Zammad through the REST API and changes only what differs. Test and live use the same files.

Both lists are empty at first, so nothing changes until you fill them. [lab/config](../lab/config) contains a working example.

## Change something

1. Edit the files in `config/`.
2. Look at the differences:

   ```bash
   ansible-playbook playbooks/configure.yml -e target=zammad_test --check --diff
   ```

3. Commit and push to `main`. The workflow **Configure** applies the change to test, and then to live. Required reviewers of the environment `live` are asked first.

Finish the setup of Zammad in the browser before the first run. The playbook stops if there is no administrator yet.

## Rules

- **Only listed attributes are managed.** If you leave out `note`, you can still edit it in the browser.
- **Listed attributes win.** The next run reverts changes made in the browser.
- **`permissions` and `groups` of a role are complete lists.** Anything missing in the file is removed from the role.
- **Nothing is deleted.** If you remove an entry from the file, the object stays in Zammad. Set `active: false` to disable it.
- **A new name creates a new object.** To rename a group, rename it in Zammad and in the file.
- **The role Admin cannot be managed**, because a mistake could lock everybody out.

## Attributes

Any attribute of the [groups](https://docs.zammad.org/en/latest/api/group.html) and [roles](https://docs.zammad.org/en/latest/api/role.html) API can be used. Common ones:

| Object | Attribute | Example |
| --- | --- | --- |
| both | `name` | `Service Desk`, or `Service Desk::Second Level` for a subgroup |
| both | `note`, `active` | `active: false` |
| group | `follow_up_possible` | `"yes"`, `new_ticket` |
| group | `email_address`, `signature` | name of an existing entry |
| role | `permissions` | `[ticket.agent, user_preferences]` |
| role | `groups` | `Service Desk: [read, create, change, overview]` or `[full]` |

Put `"yes"` and `"no"` in quotes, otherwise YAML turns them into true and false. List a parent group before its subgroups.

The Zammad API silently ignores attributes it does not know. The module in `roles/zammad_settings/library/` therefore rejects unknown names, and reads every object again after writing it.

## Access

There is no API token to store. Each run creates a token on the server that is limited to groups and roles, and deletes it at the end. It belongs to the user `zammad-as-code`, which has no password and is deactivated between the runs. Zammad's audit log shows changes under that name.

If a run is interrupted, the token expires after one hour. The next run removes it and deactivates the user.
