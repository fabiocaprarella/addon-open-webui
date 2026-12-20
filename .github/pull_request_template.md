## What

<!-- Open WebUI version bump, upstream sync, or fork fix? -->

## Checklist

- [ ] CI green (fork invariants + HTTPS smoke test)
- [ ] SSL invariants intact (`/ssl` read-only, healthcheck, secret key)
- [ ] `config.yaml` version and `build.yaml` image tags agree
- [ ] Release notes checked for migrations / auth / API-key changes
      (minor and major Open WebUI releases)
- [ ] Home Assistant backup taken before updating the installed add-on
