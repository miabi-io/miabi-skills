---
name: miabi-marketplace-templates
description: Author, test and contribute Miabi marketplace templates (the `Template` kind, a versioned template.yaml) — inputs including workspace-secret inputs, databases, volumes, configs, routes, `{{ }}` install variables vs `${{ secrets.* }}`/`${{ env.* }}` deploy-time references, optional apps (`when`), jobs (migrations and schedules), deploy strategy, entrypoint, minMiabi gates, release.yaml, upgrades, and the issue-form submission flow to github.com/miabi-io/marketplace. Use when packaging an app as a one-click template, turning a Compose file or Project into one, or submitting or updating a catalog template.
---

# Marketplace templates

A template packages apps and their databases into a **versioned one-click install** with an inputs
form. It reuses the `miabi.io/v1` engine but is **not an apply kind**: `miabi apply` refuses
`kind: Template`. For deploying your own app once, write manifests (`miabi-manifests`) instead; write a
template when other people, or other workspaces, will install the same software.

## Skeleton

```yaml
# yaml-language-server: $schema=https://raw.githubusercontent.com/miabi-io/marketplace/main/schema/template.schema.json
apiVersion: miabi.io/v1
kind: Template
metadata:
  name: umami                    # handle, ^[a-z0-9][a-z0-9-]*$; no `slug` key
  displayName: Umami
  version: 1.1.0                 # MAJOR.MINOR.PATCH; published versions are immutable
  description: Privacy-focused web analytics backed by PostgreSQL.
  category: Analytics
  icon: https://cdn.simpleicons.org/umami
  homepage: https://umami.is
  tags: [analytics, privacy]
inputs:
  - key: public_url
    label: Public URL
    placeholder: https://stats.example.com
  - key: app_secret
    label: App secret
    help: Leave blank to auto-generate.
    type: password
    generate: true
databases:
  - { name: db, engine: postgres, version: "17-alpine", placement: auto }
applications:
  - name: umami
    primary: true
    image: ghcr.io/umami-software/umami
    tag: "postgresql-v2.20.2"    # always pin
    ports: [{ container: 3000, scheme: http }]
    env:
      DATABASE_TYPE: postgresql
      DATABASE_URL: "{{ .databases.db.uri }}"
      APP_SECRET: "{{ .inputs.app_secret }}"
    secretEnv: [DATABASE_URL, APP_SECRET]
    healthcheck: { type: http, path: /api/heartbeat, port: 3000 }
routes:
  - { app: umami, host: "{{ .inputs.public_url }}" }   # host must come from an input
```

Parsing is strict: an unknown field is an error. Resources are named after the **install**, not the
template (`shop-data`, `shop-web`), so two installs never collide.

## Sections

| Section | Notes |
|---|---|
| `inputs` | `string`, `password`, `bool`, `select` (`options`), `number`, `secret`. `required`, `default`, `pattern`, `placeholder`, `help`; `generate: true` (+ `length`) fills a blank password-like input |
| `databases` | `engine` postgres, mysql, mariadb, redis, mongodb, libsql; `placement` `auto` (reuse a matching instance, default), `dedicated`, `shared` (not for redis/libsql). `resources` sizes an own instance, but the catalog linter doesn't accept it yet |
| `volumes` | Just `name`; mounted with `mounts: [{ volume, path }]` |
| `configs` | `files` (relative keys, 256 KB each, 512 KB total), `mode`, `sensitive`, `delimiters` (e.g. `["<<", ">>"]` for files with their own `{{ }}`); mounts are read-only |
| `stack` | Shared `env`/`secretEnv`; more than one app always installs as a stack |
| `applications` | `image`, `tag`, `command`, `entrypoint` (`[""]` clears), env, `secretEnv`, ports (one may be `primary`), mounts, resources, healthcheck, `restartPolicy`, `strategy`, `when`; at most one `primary: true` app |
| `jobs` | `name`, `app`, `command`, and exactly one of `schedule` (cron, UTC) or `runPolicy` (`beforeRelease`, `onRelease`); see [Jobs](#jobs) |
| `routes` | `app`, `host` from an input, optional `port`; a failed route never blocks the install |

## Install variables vs deploy-time references

| Form | Rendered | Use for |
|---|---|---|
| `{{ .inputs.<key> }}` | Once, at install | Answers and generated secrets |
| `{{ .databases.<db>.host\|port\|user\|password\|name\|uri }}` | Once, at install | Connection details (`url` = `uri`) |
| `{{ .applications.<app>.alias }}` / `.enabled` | Once, at install | A sibling's network alias; `"false"` when left out. No `.host`/`.port` form in templates |
| `${{ secrets.NAME }}` | At every deploy | A workspace secret, in `env`, `stack.env` or config files |
| `${{ env.NAME }}` | At every deploy | The app's own variable, **config files only** |

Keep credentials out of config files: put the value in `env` + `secretEnv` and write
`${{ env.NAME }}` in the file. Every app mounting that file must define `NAME` (own or stack env;
`MIABI_*` managed variables count). The stored config then holds no secret, and an upgrade can update an
unedited file.

A `type: secret` input asks the installer for a workspace secret (or to create one) and renders as
`${{ secrets.<chosen> }}`. It takes no `generate`, `pattern` or `options`, can't drive a route host or a
`when`, and the install checks the secret exists before creating anything. Prefer it over a hard-coded
`${{ secrets.NAME }}`: each workspace names secrets differently, and the linter warns.

## Optional apps and strategy

```yaml
inputs:
  - { key: worker_mode, label: Background worker, type: select, options: [dedicated, embedded], default: dedicated }
applications:
  - name: server
    primary: true
    strategy: recreate           # stop the old container first: forges, single-writer data
    env:
      EMBEDDED_WORKER: '{{ if eq .inputs.worker_mode "embedded" }}true{{ else }}false{{ end }}'
  - name: worker
    when: { input: worker_mode, equals: dedicated }   # or { input: flag } for a bool, or in: [a, b]
```

A left-out app takes its only-used volumes, configs, databases and routes with it. The primary app
can't be conditional, and `password`/`secret` inputs can't drive `when`. The answer is stored, so
upgrades keep the choice. `strategy` is `rolling` (default) or `recreate`; canary is per install in
the console, never in a template.

## Jobs

```yaml
jobs:
  - name: migrate
    app: web                      # an application of this template
    runPolicy: beforeRelease      # a failure fails web's deploy; the old release keeps serving
    command: ["bin/migrate"]      # not interpolated; pass install values through env
    timeoutSeconds: 600           # required here; × (backoffLimit + 1) must fit in 30 minutes
    backoffLimit: 3               # the database may still be starting on a first install
  - name: cleanup
    app: web
    schedule: "0 3 * * *"
    command: ["bin/cleanup"]
    concurrencyPolicy: forbid     # schedule only; backoffLimit is runPolicy only
```

Use a job instead of a one-shot app or a container running `crond`. It runs the app's image with the
app's env unless it sets `image`/`tag`, `env`/`secretEnv`, `entrypoint` or `inheritEnv: false`; it also
takes `historyLimit` and `when`. `once` and `onChange` exist for `kind: Job` only.

- Migrations must be safe to run again: they run on every deploy, and retries repeat them. Rollbacks skip them.
- Let the job inherit database variables from its app. An upgrade can't resolve `{{ .databases.* }}` again.
- `beforeRelease` holds back only its own app; a sibling sharing the database may start first.

## Version gates — set `minMiabi`

| Feature | Needs Miabi |
|---|---|
| `restartPolicy` | 1.10.10 |
| A `primary` port | 1.10.31 |
| `entrypoint` | 1.10.36 |
| `when`, `type: secret`, `strategy`, `${{ … }}` references | 1.10.37 |
| `jobs` | 1.10.40 |

Older servers skip a version whose schema they can't parse and keep offering the previous one. A
`${{ … }}` reference doesn't change the schema, so an old server would list the version and fail to
install it: always set `minMiabi: "1.10.37"` when you use one.

## Rules for agents

1. Never put a literal password, token or key in a template. Use a `password` input with
   `generate: true`, or a `secret` input, and list the variable in `secretEnv`.
2. Pin image tags; never `latest`. The catalog pins digests in `release.yaml` for you.
3. No host binds, privileged flags or host networking: the validator rejects them.
4. Don't edit a published version. Publish a new `metadata.version`.
5. Test before submitting (below), and say what you could not test.

## Test a template

In the console: **Marketplace → Import**, paste the YAML, then install it from the **Custom** tab.
Through the API (workspace ID in the path, token with write scope):

```bash
curl -fsS -X POST "$MIABI_SERVER/api/v1/workspaces/$WS/marketplace/templates/import" \
  -H "Authorization: Bearer $MIABI_TOKEN" -H 'Content-Type: application/json' \
  --data "$(jq -Rs '{yaml: .}' template.yaml)"
curl -fsS -X POST "$MIABI_SERVER/api/v1/workspaces/$WS/marketplace/install/jobs" \
  -H "Authorization: Bearer $MIABI_TOKEN" -H 'Content-Type: application/json' \
  -d '{"name": "umami", "display_name": "stats", "inputs": {"public_url": "https://stats.example.com"}}'
# then poll GET …/marketplace/install/jobs/<id> until status is no longer "running"
```

Check that every app reaches *running*, the health check passes, and the generated secrets are stored
encrypted. Re-importing the same `name` and `version` replaces a custom template.

## Upgrades

Users upgrade deliberately from **Marketplace → Installed**. An upgrade moves apps to the new image,
adds new env variables, volumes and configs, updates a config file left unedited since install, and
follows a new `command`, `entrypoint` or `strategy` unless the user changed the app's own. Changed or
removed env values, new databases and new apps are reported as warnings, never applied. Jobs are added,
updated and removed to match the new version; a paused schedule stays paused. An app the new version
drops keeps running, so when a job replaces an app, tell users to delete the old one. Explain breaking
steps in the release notes.

## Contribute to the catalog

Templates are submitted through **issues** on https://github.com/miabi-io/marketplace, not pull
requests: PRs from forks that touch `official/` or `community/` fail CI.

1. Test the template in Miabi (above). A custom template's page has **Submit to marketplace**, which
   opens the issue prefilled.
2. Open **Submit a template**: paste the manifest, describe the app ("What it is" becomes the README),
   link the upstream repository.
3. A bot validates it, checks every image resolves, pins digests, opens a PR and reports on the issue.
   Edit the issue to re-run it. A maintainer reviews and merges; the catalog redeploys and Miabi
   installs pick it up within 15 minutes.

| Tier | When |
|---|---|
| Official | Upstream on GitHub with 500+ stars, first release over a year ago, a release in the last 12 months, not archived |
| Community | Everything else |

Submitting from the upstream repository's owner account (or a public member of its organisation)
marks the template **Verified**. A new version keeps its tier.

- **New image tags:** open **Update a template** with `app=tag` lines, or `job/<name>=tag` for a job's own
  image (empty = newest tag in each
  image's major); tick **Breaking change** if installs need manual steps. The catalog keeps the newest
  5 versions; older installs still upgrade.
- **Any other change:** submit the full manifest again with a higher `metadata.version`; the
  **Release notes** field becomes the version's notes.
- **Broken template:** open **Report a broken template**.

Each version directory holds `template.yaml` and a `release.yaml` (`released`, `notes`, `breaking`,
`requiresFrom`, `images` and `jobImages` digests). Release data lives outside the manifest because older servers reject
unknown manifest fields. Maintainers check with `make lint-strict`, `make check-images` and
`make e2e T="<names>" ARGS=--upgrade`; the schema is `schema/template.schema.json` in that repository.

Docs: https://docs.miabi.io/docs/marketplace/creating-a-template
