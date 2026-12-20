#!/usr/bin/env python3
"""Static invariants for the SSL fork.

These checks are intentionally dependency-free so they can run in CI and
locally with nothing but Python 3. They guard the pieces that must survive
both Open WebUI version bumps and merges from the upstream add-on.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
errors: list[str] = []


def read(relative: str) -> str:
    path = ROOT / relative
    if not path.is_file():
        errors.append(f"missing file: {relative}")
        return ""
    return path.read_text(encoding="utf-8")


def require(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)


config = read("open-webui/config.yaml")
build = read("open-webui/build.yaml")
dockerfile = read("open-webui/Dockerfile")
run_sh = read("open-webui/run.sh")
healthcheck = read("open-webui/healthcheck.sh")
changelog = read("open-webui/CHANGELOG.md")

# The add-on version is the Open WebUI version, optionally followed by a
# fourth numeric component for fork-only revisions (0.14.3.1). A hyphen
# suffix would parse as a semver pre-release and Home Assistant would treat
# it as older than the plain version, so it must never be used here.
version_match = re.search(r'^version:\s*"?([0-9][^"\s]*)"?\s*$', config, re.M)
require(version_match is not None, "config.yaml: no version found")
addon_version = version_match.group(1) if version_match else ""
require(
    re.fullmatch(r"\d+\.\d+\.\d+(\.\d+)?", addon_version) is not None,
    f"config.yaml: version {addon_version!r} must be X.Y.Z or X.Y.Z.N",
)
upstream_version = ".".join(addon_version.split(".")[:3])

for arch in ("aarch64", "amd64"):
    image_match = re.search(
        rf"^\s*{arch}:\s*ghcr\.io/open-webui/open-webui:v([0-9][^\s]*)\s*$",
        build,
        re.M,
    )
    require(image_match is not None, f"build.yaml: no {arch} image found")
    if image_match:
        require(
            image_match.group(1) == upstream_version,
            f"build.yaml: {arch} image v{image_match.group(1)} does not match "
            f"config.yaml upstream version {upstream_version}",
        )

# SSL fork invariants: /ssl mounted read-only, data folder preserved.
require(
    re.search(r"type:\s*ssl\s*\n\s*read_only:\s*[Tt]rue", config) is not None,
    "config.yaml: ssl map must exist and be read-only",
)
require(
    "path: /app/backend/data" in config,
    "config.yaml: addon_config must stay mounted at /app/backend/data",
)
require("host_network: True" in config or "host_network: true" in config,
        "config.yaml: host_network must stay enabled")

# Startup invariants.
require("UVICORN_SSL_CERTFILE" in run_sh and "UVICORN_SSL_KEYFILE" in run_sh,
        "run.sh: direct-HTTPS certificate checks are missing")
require("WEBUI_SECRET_KEY_FILE" in run_sh and "/app/backend/data/.webui_secret_key" in run_sh,
        "run.sh: persistent secret key handling is missing")
require("<redacted>" in run_sh,
        "run.sh: secret-looking env vars must stay masked in logs")

# Healthcheck invariants: scheme follows the configured TLS settings.
require("UVICORN_SSL_CERTFILE" in healthcheck and "https" in healthcheck,
        "healthcheck.sh: HTTPS-aware check is missing")
require("/health" in healthcheck, "healthcheck.sh: must probe /health")
require("healthcheck.sh" in dockerfile and "HEALTHCHECK" in dockerfile,
        "Dockerfile: custom healthcheck is not wired up")

# The current add-on version must have a changelog entry; Home Assistant
# shows open-webui/CHANGELOG.md as the update changelog.
require(
    f"## [{addon_version}]" in changelog,
    f"CHANGELOG.md: no entry for add-on version {addon_version}",
)

if errors:
    print("Fork invariant checks FAILED:")
    for error in errors:
        print(f"  - {error}")
    sys.exit(1)

print(f"Fork invariant checks passed (Open WebUI {upstream_version}, "
      f"add-on version {addon_version}).")
