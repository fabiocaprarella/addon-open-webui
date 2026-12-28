#!/usr/bin/env python3
"""Check for a new stable Open WebUI release and bump the add-on to it.

GitHub-native replacement for the Renovate custom managers that used to
watch open-webui/config.yaml and open-webui/build.yaml. Run daily by
.github/workflows/open-webui-update.yml; can also be run by hand.

Policy (see MAINTENANCE.md):
- a fresh release soaks for SOAK_DAYS before it is proposed;
- a release whose notes mention security fixes skips the soak;
- nothing is merged automatically: this script only edits files in the
  working tree, the workflow opens a pull request for a human.

Outputs key=value lines on stdout and, when $GITHUB_OUTPUT is set,
appends them there for the workflow to consume.
"""

import argparse
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

SOAK_DAYS = 2
RELEASES_URL = "https://api.github.com/repos/open-webui/open-webui/releases/latest"
SECURITY_RE = re.compile(r"security|cve-\d|vulnerab", re.IGNORECASE)
VERSION_RE = re.compile(r'^version:\s*"(?P<version>[^"]+)"', re.MULTILINE)


def parse_version(text):
    return tuple(int(part) for part in text.strip().lstrip("v").split("."))


def upstream_version(addon_version):
    """0.14.3.1 (fork-only fix) -> 0.14.3 (Open WebUI release)."""
    return ".".join(addon_version.split(".")[:3])


def fetch_latest_release():
    request = urllib.request.Request(
        RELEASES_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "addon-open-webui-update-check",
        },
    )
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def apply_update(root, latest, today):
    config = root / "open-webui" / "config.yaml"
    build = root / "open-webui" / "build.yaml"
    changelog = root / "open-webui" / "CHANGELOG.md"

    text = config.read_text()
    text, count = VERSION_RE.subn(f'version: "{latest}"', text, count=1)
    if count != 1:
        raise SystemExit("config.yaml: version line not found")
    config.write_text(text)

    text = build.read_text()
    text, count = re.subn(
        r"(ghcr\.io/open-webui/open-webui:)v[0-9][^\s]*",
        rf"\g<1>v{latest}",
        text,
    )
    if count != 2:
        raise SystemExit(f"build.yaml: expected 2 image tags, updated {count}")
    build.write_text(text)

    entry = (
        f"## [{latest}] - {today.isoformat()}\n\n"
        f"- Update Open WebUI to v{latest}.\n\n"
    )
    text = changelog.read_text()
    if f"## [{latest}]" not in text:
        if text.startswith("# Changelog\n"):
            text = "# Changelog\n\n" + entry + text[len("# Changelog\n"):].lstrip("\n")
        else:
            text = entry + text
        changelog.write_text(text)


def emit(values):
    lines = [f"{key}={value}" for key, value in values.items()]
    print("\n".join(lines))
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="report what would happen without editing files",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="skip the soak period (manual runs only)",
    )
    args = parser.parse_args(argv)
    root = Path(args.root)

    config_text = (root / "open-webui" / "config.yaml").read_text()
    match = VERSION_RE.search(config_text)
    if not match:
        raise SystemExit("config.yaml: version line not found")
    current = upstream_version(match.group("version"))

    release = fetch_latest_release()
    latest = release["tag_name"].strip().lstrip("v")
    values = {
        "updated": "false",
        "current": current,
        "latest": latest,
        "release_url": release.get("html_url", ""),
        "reason": "",
    }

    if parse_version(latest) <= parse_version(current):
        values["reason"] = f"already on latest stable ({current})"
        emit(values)
        return 0

    published = datetime.fromisoformat(
        release["published_at"].replace("Z", "+00:00")
    )
    security = bool(
        SECURITY_RE.search(release.get("name") or "")
        or SECURITY_RE.search(release.get("body") or "")
    )
    values["security"] = str(security).lower()
    soak_until = published + timedelta(days=SOAK_DAYS)
    if not args.force and not security and datetime.now(timezone.utc) < soak_until:
        values["reason"] = (
            f"v{latest} published {published.date()}, "
            f"soaking until {soak_until.date()}"
        )
        emit(values)
        return 0

    values["updated"] = "true"
    values["reason"] = (
        "security release, soak skipped" if security else "soak period over"
    )
    if args.dry_run:
        values["reason"] += " (dry run, files untouched)"
    else:
        apply_update(root, latest, datetime.now(timezone.utc).date())
    emit(values)
    return 0


if __name__ == "__main__":
    sys.exit(main())
