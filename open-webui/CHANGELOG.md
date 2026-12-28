# Changelog

This fork versions the add-on after the Open WebUI release it ships
(`X.Y.Z`, with an optional fourth component `X.Y.Z.N` for fork-only
fixes that must reach Home Assistant as an update).

## [0.14.3] - 2026-12-20

- Update Open WebUI from 0.12.0 to 0.14.3, skipping the slow upstream
  add-on cadence. Includes upstream security fixes (0.14.1/0.14.2) and
  the new HTTP-only cookie browser sessions: sign in again after
  updating. Database migrations are irreversible: take a Home
  Assistant backup before updating.
- Add fork maintenance: invariant tests, CI with an HTTPS container
  smoke test, and automated update pull requests without automerge.

## [0.12.0] - 2026-12-19

- Initial fork release, based on upstream add-on 1.74.0.
- Mount Home Assistant's `/ssl` folder read-only so Open WebUI serves
  direct HTTPS through Uvicorn (`UVICORN_SSL_CERTFILE` /
  `UVICORN_SSL_KEYFILE`).
- HTTP/HTTPS-aware healthcheck, persistent secret key in the add-on
  data folder, explicit certificate checks at startup, and masking of
  secret-looking environment variables in logs.

## Upstream add-on history

Releases before the fork used the original add-on's own 1.x numbering;
see the
[upstream changelog](https://github.com/lindehoff/addon-open-webui/blob/main/open-webui/CHANGELOG.md).
