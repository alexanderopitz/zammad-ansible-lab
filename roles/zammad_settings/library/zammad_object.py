#!/usr/bin/python
"""Ansible module: create or update one Zammad object through the REST API."""

DOCUMENTATION = r"""
module: zammad_object
short_description: Create or update a Zammad group or role
description:
  - Changes only the attributes you list. Never deletes an object, set C(active) to false instead.
  - The API ignores attributes it does not know. This module fails instead, and reads
    every object again after writing it.
options:
  url:
    description: Base URL of Zammad.
    type: str
    required: true
  token:
    description: API token with the permission to manage the object type.
    type: str
    required: true
  type:
    description: Object type, as in the API path.
    type: str
    required: true
    choices: [groups, roles]
  attributes:
    description: Desired attributes. C(name) identifies the object, ignoring case.
    type: dict
    required: true
author: Zammad as Code contributors
"""

EXAMPLES = r"""
- name: Manage a group
  zammad_object:
    url: http://127.0.0.1:8080
    token: "{{ token }}"
    type: groups
    attributes:
      name: Service Desk
      note: First contact for all requests
"""

RETURN = r"""
id:
  description: ID of the object. Not set if it would be created in check mode.
  returned: success
  type: int
"""

import json  # noqa: E402

from ansible.module_utils.basic import AnsibleModule  # noqa: E402
from ansible.module_utils.urls import fetch_url  # noqa: E402

PAGE = 100
# The API leaves out these references while they are empty.
OPTIONAL = {"groups": {"email_address", "signature"}, "roles": set()}
READ_ONLY = {"id", "created_at", "updated_at", "created_by", "updated_by", "created_by_id", "updated_by_id"}


def normalize(key, value):
    """Bring values that mean the same into the same form."""
    if key == "permissions":
        return sorted(set(value or []))
    if key == "groups":
        return {
            name: sorted({access} if isinstance(access, str) else set(access)) for name, access in (value or {}).items()
        }
    return None if value == "" else value


def problems(kind, desired, known):
    """Describe attributes that the API would ignore or misinterpret."""
    found = []
    for key, value in desired.items():
        if key in READ_ONLY or (key not in known and key not in OPTIONAL[kind]):
            found.append(f"'{key}' is not an attribute that can be set for {kind}")
        elif isinstance(value, bool) and isinstance(known.get(key), str):
            found.append(f"'{key}' must be text. Put yes and no in quotes")
        elif key == "permissions" and not isinstance(value, list):
            found.append("'permissions' must be a list")
        elif key == "groups" and not isinstance(value, dict):
            found.append("'groups' must map group names to access rights")
    return found


def differences(desired, current):
    """Return the desired attributes that differ, and their current values."""
    after = {key: value for key, value in desired.items() if normalize(key, value) != normalize(key, current.get(key))}
    return {key: current.get(key) for key in after}, after


def find(objects, name):
    return next((item for item in objects if item["name"].casefold() == name.casefold()), None)


class Api:
    def __init__(self, module):
        self.module = module
        self.base = f"{module.params['url'].rstrip('/')}/api/v1/{module.params['type']}"

    def call(self, method, path="", data=None):
        response, info = fetch_url(
            self.module,
            self.base + path,
            method=method,
            data=None if data is None else json.dumps(data),
            headers={
                "Authorization": f"Token token={self.module.params['token']}",
                "Accept": "application/json",  # otherwise errors arrive as an HTML page
                "Content-Type": "application/json",
            },
            timeout=60,
        )
        body = response.read() if response and info["status"] < 400 else info.get("body", b"")
        try:
            content = json.loads(body)
        except ValueError:
            content = {}
        if not 200 <= info["status"] < 300:
            reason = content.get("error_human") or content.get("error") or info["msg"]
            self.module.fail_json(msg=f"{method} {self.base + path} failed with status {info['status']}: {reason}")
        return content

    def all(self):
        objects, page = [], 1
        while True:
            batch = self.call("GET", f"?expand=true&page={page}&per_page={PAGE}")
            objects += batch
            if len(batch) < PAGE:
                return objects
            page += 1


def main():
    module = AnsibleModule(
        argument_spec={
            "url": {"type": "str", "required": True},
            "token": {"type": "str", "required": True, "no_log": True},
            "type": {"type": "str", "required": True, "choices": ["groups", "roles"]},
            "attributes": {"type": "dict", "required": True},
        },
        supports_check_mode=True,
    )
    kind = module.params["type"]
    desired = module.params["attributes"]
    name = desired.get("name")
    if not isinstance(name, str) or not name:
        module.fail_json(msg="attributes must contain a name")

    api = Api(module)
    objects = api.all()
    current = find(objects, name)
    # Zammad always has built-in groups and roles, so there is an example to compare with.
    found = problems(kind, desired, current or (objects[0] if objects else {}))
    if found:
        module.fail_json(msg=f"{name}: {'; '.join(found)}.")

    before, after = differences(desired, current or {})
    result = {"changed": bool(after), "diff": {"before": before if current else {}, "after": after}}
    if current:
        result["id"] = current["id"]
    if not after or module.check_mode:
        module.exit_json(**result)

    if current:
        api.call("PUT", f"/{current['id']}", after)
    else:
        result["id"] = api.call("POST", "", desired)["id"]

    stored = find(api.all(), name) or {}
    unsaved = differences(desired, stored)[1]
    if unsaved:
        module.fail_json(
            msg=f"{name}: Zammad did not store these values as given: {json.dumps(unsaved)}. "
            f"It stored: {json.dumps({key: stored.get(key) for key in unsaved})}."
        )
    module.exit_json(**result)


if __name__ == "__main__":
    main()
