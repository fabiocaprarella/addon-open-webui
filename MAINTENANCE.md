# Fork maintenance

This repository is a fork of
[lindehoff/addon-open-webui](https://github.com/lindehoff/addon-open-webui)
that adds direct HTTPS support: Home Assistant's `/ssl` folder is mounted
read-only so Open WebUI can serve TLS itself through Uvicorn
(`UVICORN_SSL_CERTFILE` / `UVICORN_SSL_KEYFILE`), with an HTTP/HTTPS-aware
healthcheck and a persistent secret key in the add-on data folder.

The goal is to stay close to two upstreams without depending on either
one's release cadence:

1. **Open WebUI** (`open-webui/open-webui`) — the application itself.
2. **lindehoff/addon-open-webui** — the original Home Assistant add-on.

## What must never be lost

The fork delta is deliberately small. These pieces are guarded by
`tests/check_fork.py` in CI and must survive every update and merge:

- `open-webui/config.yaml`: `ssl` map with `read_only: True`,
  `addon_config` mounted at `/app/backend/data`, `host_network: True`.
- `open-webui/run.sh`: certificate/key presence checks, persistent
  `WEBUI_SECRET_KEY_FILE`, masking of secret-looking env vars in logs.
- `open-webui/healthcheck.sh` + `Dockerfile`: healthcheck that follows the
  configured scheme (HTTP or HTTPS) and port.
- Version consistency: `config.yaml` version and both `build.yaml` image
  tags always name the same Open WebUI release.

## Versioning

The add-on `version` in `config.yaml` is the Open WebUI version
(`X.Y.Z`). A fork-only fix that must reach Home Assistant as an update
appends a fourth numeric component (`X.Y.Z.1`, `X.Y.Z.2`, …). Never use a
hyphen suffix: Home Assistant parses `X.Y.Z-1` as a semver pre-release and
treats it as *older* than `X.Y.Z`, so the update would never be offered.
The next Open WebUI bump resets the version to the plain upstream `X.Y.Z`.

Every version bump adds an entry at the top of
`open-webui/CHANGELOG.md` under a `## [X.Y.Z] - YYYY-MM-DD` heading;
Home Assistant shows that file as the update changelog.
`tests/check_fork.py` fails when the current add-on version has no
changelog entry.

## Updating Open WebUI

Renovate (see `renovate.json5`) opens a grouped pull request bumping
`config.yaml` and `build.yaml` together. Policy:

- **Patch releases**: merge after CI is green, once the release is at
  least 2 days old (Renovate's `minimumReleaseAge`).
- **Minor/major releases**: read the Open WebUI release notes first,
  especially database migrations, authentication and API-key changes.
- **Security fixes**: fast-track; do not wait for the soak period.
- Nothing automerges. A human merges every update.

Before updating the add-on in Home Assistant, take a backup. Open WebUI
database migrations can be irreversible; rollback means restoring the
backup and the previous add-on version, not just downgrading the image.

After updating, verify: HTTPS login, existing users/chats/models intact,
and any API keys in use still work with their endpoint restrictions.

## Syncing with lindehoff

When the upstream add-on publishes changes, merge them in a dedicated
branch and pull request — never force-push, never rebase the fork delta
away:

```bash
git remote add upstream https://github.com/lindehoff/addon-open-webui
git fetch upstream
git checkout -b sync/upstream-YYYY-MM-DD origin/main
git merge upstream/main
# resolve conflicts keeping the invariants above, then:
python3 tests/check_fork.py
```

If upstream ever merges native SSL support, prefer theirs and retire the
fork delta piece by piece.

## CI

`.github/workflows/ci.yml` runs on every pull request:

1. **Fork invariants** — `tests/check_fork.py` plus shell syntax checks.
2. **Container smoke test** — builds the add-on image for amd64, starts it
   with a throwaway certificate mounted at `/ssl`, and requires
   `GET /health` to answer over HTTPS while plain HTTP is refused.
