#!/usr/bin/env python3
"""Choose and record the Zammad release of each environment.

  release.py plan [--min-age-days N]     decide what to update, as key=value lines
  release.py newest                      print the newest Zammad release, as key=value lines
  release.py set ENV RELEASE SHA256      record a deployed release (ENV: test, live)
  release.py block RELEASE               never offer this release again

Uses the Python standard library only.
"""

import argparse
import hashlib
import json
import os
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "zammad/zammad-docker-compose"
RELEASES_URL = f"https://api.github.com/repos/{REPO}/releases?per_page=50"
COMPOSE_URL = f"https://raw.githubusercontent.com/{REPO}/{{}}/docker-compose.yml"
RELEASE = re.compile(r"v(\d+)\.(\d+)\.(\d+)")
SHA256 = re.compile(r"[0-9a-f]{64}")


def version(tag):
    match = RELEASE.fullmatch(tag)
    if not match:
        raise ValueError(f"not a release tag: {tag!r}")
    return tuple(int(part) for part in match.groups())


def release_file(root, env):
    return root / "inventory" / "group_vars" / f"zammad_{env}" / "release.yml"


def read_release(root, env):
    text = release_file(root, env).read_text(encoding="utf-8")
    values = dict(re.findall(r"^(zammad_release\w*): (\S+)$", text, re.MULTILINE))
    return values["zammad_release"], values["zammad_release_sha256"]


def write_release(root, env, tag, sha256):
    version(tag)
    if not SHA256.fullmatch(sha256):
        raise ValueError("not a SHA-256 checksum")
    path = release_file(root, env)
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"^zammad_release: .*$", f"zammad_release: {tag}", text, flags=re.MULTILINE)
    text = re.sub(
        r"^zammad_release_sha256: .*$", f"zammad_release_sha256: {sha256}", text, flags=re.MULTILINE
    )
    path.write_text(text, encoding="utf-8", newline="\n")


def read_blocked(root):
    path = root / "inventory" / "blocked-releases.txt"
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    return {line.strip() for line in lines if line.strip() and not line.startswith("#")}


def block(root, tag):
    version(tag)
    if tag not in read_blocked(root):
        path = root / "inventory" / "blocked-releases.txt"
        with path.open("a", encoding="utf-8", newline="\n") as file:
            file.write(f"{tag}\n")


def newest(releases, blocked, min_age_days, now):
    """Return the newest stable, unblocked release that is old enough, or None."""
    limit = now - timedelta(days=min_age_days)
    tags = [
        item["tag_name"]
        for item in releases
        if not item["draft"]
        and not item["prerelease"]
        and RELEASE.fullmatch(item["tag_name"])
        and item["tag_name"] not in blocked
        and datetime.fromisoformat(item["published_at"].replace("Z", "+00:00")) <= limit
    ]
    return max(tags, key=version, default=None)


def plan(candidate, test, live, blocked):
    """Return (release, update_test, update_live). Live never gets ahead of test."""
    update_test = candidate is not None and version(candidate) > version(test)
    release = candidate if update_test else test
    update_live = version(release) > version(live) and release not in blocked
    return release, update_test, update_live


def fetch(url):
    headers = {"User-Agent": "zammad-as-code"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as response:
        return response.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    plan_parser = commands.add_parser("plan")
    plan_parser.add_argument("--min-age-days", type=int, default=2)
    commands.add_parser("newest")
    set_parser = commands.add_parser("set")
    set_parser.add_argument("env", choices=["test", "live"])
    set_parser.add_argument("release")
    set_parser.add_argument("sha256")
    commands.add_parser("block").add_argument("release")
    args = parser.parse_args()

    if args.command == "set":
        write_release(ROOT, args.env, args.release, args.sha256)
    elif args.command == "block":
        block(ROOT, args.release)
    elif args.command == "newest":
        releases = json.loads(fetch(RELEASES_URL))
        release = newest(releases, set(), 0, datetime.now(timezone.utc))
        print(f"release={release}")
        print(f"sha256={hashlib.sha256(fetch(COMPOSE_URL.format(release))).hexdigest()}")
    else:
        blocked = read_blocked(ROOT)
        test, test_sha256 = read_release(ROOT, "test")
        live, _ = read_release(ROOT, "live")
        releases = json.loads(fetch(RELEASES_URL))
        candidate = newest(releases, blocked, args.min_age_days, datetime.now(timezone.utc))
        release, update_test, update_live = plan(candidate, test, live, blocked)
        # Hash the file once. Test and live must both receive exactly these bytes.
        sha256 = hashlib.sha256(fetch(COMPOSE_URL.format(release))).hexdigest() if update_test else test_sha256
        print(f"release={release}")
        print(f"sha256={sha256}")
        print(f"update_test={str(update_test).lower()}")
        print(f"update_live={str(update_live).lower()}")


if __name__ == "__main__":
    main()
