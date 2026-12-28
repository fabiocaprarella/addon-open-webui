# Open WebUI Add-on for Home Assistant (SSL fork)

[![CI](https://github.com/fabiocaprarella/addon-open-webui/actions/workflows/ci.yml/badge.svg)](https://github.com/fabiocaprarella/addon-open-webui/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/fabiocaprarella/addon-open-webui.svg)](LICENSE)
[![Last commit](https://img.shields.io/github/last-commit/fabiocaprarella/addon-open-webui.svg)](https://github.com/fabiocaprarella/addon-open-webui/commits/main)

A [Home Assistant](https://home-assistant.io) add-on repository for
[Open WebUI](https://openwebui.com), the extensible, self-hosted AI
interface. This fork tracks the latest stable Open WebUI release and
adds **direct HTTPS support**: Home Assistant's `/ssl` folder is mounted
read-only, so Open WebUI can serve TLS itself through Uvicorn — no
reverse proxy needed, and certificates stay where Home Assistant and
other add-ons already keep them.

[![Add add-on repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https://github.com/fabiocaprarella/addon-open-webui)

## What this fork adds

- **Direct HTTPS**: `/ssl` mounted read-only; point
  `UVICORN_SSL_CERTFILE` / `UVICORN_SSL_KEYFILE` at your certificates
  (see [DOCS.md](open-webui/DOCS.md) for a full example).
- **HTTP/HTTPS-aware healthcheck** that follows the configured scheme
  and port, instead of assuming plain HTTP.
- **Persistent secret key** in the add-on data folder, so sessions and
  API keys survive restarts and updates.
- **Secret-looking environment variables are masked** in the add-on log.
- **Current Open WebUI**: updates are proposed automatically as pull
  requests (2-day soak, security releases fast-tracked) and merged by a
  human after CI — fork invariants plus an HTTPS container smoke test.
  The add-on version equals the Open WebUI version it ships.
- **GitHub-native automation only**: Dependabot and GitHub Actions, no
  third-party update services. Policy and history in
  [MAINTENANCE.md](MAINTENANCE.md).

## Documentation

- [Add-on documentation](open-webui/DOCS.md) — configuration, HTTPS
  setup and migration notes.
- [Changelog](open-webui/CHANGELOG.md)
- [Maintenance policy](MAINTENANCE.md) — how updates and upstream syncs
  are handled.

## Credits

Fork of [lindehoff/addon-open-webui](https://github.com/lindehoff/addon-open-webui).
Upstream changes are merged in when published; if upstream ever gains
native SSL support, this fork's delta will be retired in its favour.
