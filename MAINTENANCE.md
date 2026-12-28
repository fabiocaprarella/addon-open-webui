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

Only GitHub-native automation is used; no third-party update service.
Dependabot (`.github/dependabot.yml`) watches GitHub Actions and
pre-commit hooks. Dependabot has no custom regex managers, so the
Open WebUI version itself is watched by
`.github/workflows/open-webui-update.yml`: daily it runs
`scripts/check_open_webui_update.py`, which bumps `config.yaml`,
`build.yaml` and `CHANGELOG.md` together and opens a pull request.
Policy:

- **Patch releases**: merge after CI is green, once the release is at
  least 2 days old (the script's soak period).
- **Minor/major releases**: read the Open WebUI release notes first,
  especially database migrations, authentication and API-key changes.
- **Security fixes**: fast-track; the script skips the soak when the
  release notes mention security fixes.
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

## Keeping this file current

This file is the fork's maintenance logbook. Every change to how the
fork is maintained — automation, update policy, versioning, CI, release
process, or the fork delta itself — must update this file in the same
pull request, describing what changed and why. If a change is not
recorded here, it is not done.

### Maintenance changes

- **2026-12-28 — Renovate removed, GitHub-native automation only.**
  `renovate.json5`, the `renovatebot/pre-commit-hooks` hook and the
  `# renovate:` comments in `config.yaml`/`build.yaml` were removed so
  the fork does not depend on a third-party service that could become
  paid. Dependabot (`.github/dependabot.yml`) now watches GitHub
  Actions (weekly, grouped, 3-day cooldown) and pre-commit hooks
  (monthly, grouped, 7-day cooldown). The Open WebUI version bump,
  which Dependabot cannot express, is handled by
  `.github/workflows/open-webui-update.yml` +
  `scripts/check_open_webui_update.py` (daily check, 2-day soak,
  security releases fast-tracked, pull request opened for a human
  merge, CI dispatched explicitly because `GITHUB_TOKEN` pull requests
  do not trigger workflows). The Renovate GitHub App must be
  uninstalled from the repository after this change merges, otherwise
  it opens an onboarding pull request.

- **2026-12-28 — Repository showcase cleanup.** The root `README.md`
  was rewritten for this fork (it still carried upstream badges, links
  and an install button pointing at the upstream repository), the
  committed `.DS_Store` was removed and `.gitignore` added, and
  `open-webui/README.md` now states the SSL difference up front.

## Releases

`.github/workflows/release.yml` is GitHub-native: when a new add-on
version in `config.yaml` reaches `main`, it publishes a GitHub release
tagged `vX.Y.Z` with notes extracted from `open-webui/CHANGELOG.md` by
`scripts/release_notes.py`. There is no separate release numbering:
the add-on version is the Open WebUI version, and the changelog is the
single source of truth. A manual `workflow_dispatch` run publishes the
current version if its tag is missing.

- **2026-12-28 — semantic-release removed, changelog cleaned up.**
  The inherited semantic-release setup (third-party action, unpinned
  global npm installs, its own 1.0.x numbering colliding with the
  add-on version) was replaced by the GitHub-native release workflow
  above; `release.config.js` and `.github/changelog-template.hbs` were
  deleted. `open-webui/CHANGELOG.md` shrank from 1616 lines to the
  fork's own entries plus a link to the upstream history, which Home
  Assistant no longer has to render as the update changelog.
