#!/usr/bin/env python3
"""Print the CHANGELOG.md section for one add-on version.

Used by .github/workflows/release.yml to build GitHub release notes
from open-webui/CHANGELOG.md, so the changelog stays the single
source of truth for what changed in each version.
"""

import argparse
import re
import sys
from pathlib import Path


def section(changelog, version):
    pattern = re.compile(
        rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(changelog)
    if not match:
        raise SystemExit(f"no changelog section for version {version}")
    return match.group(1).strip() + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", help="add-on version, e.g. 0.14.3")
    parser.add_argument(
        "--changelog",
        default="open-webui/CHANGELOG.md",
        help="path to the changelog file",
    )
    args = parser.parse_args(argv)
    sys.stdout.write(section(Path(args.changelog).read_text(), args.version))
    return 0


if __name__ == "__main__":
    sys.exit(main())
