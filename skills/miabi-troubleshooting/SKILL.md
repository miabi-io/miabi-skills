---
name: miabi-troubleshooting
description: Diagnose Miabi problems — failed or stuck deploys, unhealthy releases, containers or Swarm tasks that keep restarting or getting replaced, health-check loops, apps that can't reach each other, routes that are offline or return 404, apply/GitOps errors (409, unresolvable references, refused changes, NODE_VOLUME_CONFLICT, INSTANCE_EXISTS, DATABASE_NAME_TAKEN), certificates that don't serve, and refused requests (maintenance, read-only workspaces, missing scopes). Use whenever something on Miabi isn't working or behaves unexpectedly.
---

# Troubleshooting

Gather facts before changing anything; read-only commands first.

```bash
miabi apps status web -o json
miabi apps deployments web                     # find the failing NUMBER
miabi apps logs web --deployment <n>           # build + rollout log of that deploy
miabi apps logs web --tail 300                 # runtime log
miabi apps releases web                        # rollback targets
```

With `miabi mcp`: prompts `diagnose_deployment`, `app_health`; tools `list_events`, `list_alerts`, `get_traffic`.

## Deploy failed

| Symptom | Likely cause | Fix |
|---|---|---|
| Build log fails | Dockerfile/buildpack error, private repo without `GitRepository` (`auth: token`) | Fix build; add credential |
| Pull fails / unauthorized | Private image without `registry` | Add a `Registry` and set `spec.registry` |
| Never turns healthy | Wrong `path`/`port`, slow start, app binds `127.0.0.1` | Fix check, add `startPeriodSeconds`, bind `0.0.0.0` |
| Worker task replaced in a loop | Web image's baked `HEALTHCHECK` on a worker | `healthcheck: { type: none }` |
| Crash on start with read-only root | App writes to `/tmp` or similar | Mount a volume there, or drop `readOnlyRootFilesystem` |
| Refused `runAsUser` | Restricted security profile | Numeric non-root uid (`"1000"`) |
| Service won't schedule | Constraint matches no node, location has no swarm | Fix constraints; use `runtime: container` |
| Canary did nothing on first deploy | Canary needs a running release | Expected; the first deploy is a straight rollout |

A failed deploy leaves the previous release serving. Roll back only with the user's agreement:
`miabi apps rollback web --to-previous --wait`.

## App can't reach another app

- Use the app **name** (`{{ .applications.api }}` → `http://api:8080`), not container names.
- Different locations, or different nodes without a swarm → not reachable; apply refuses such references.
- Target not redeployed since Miabi 1.10 → no name alias yet; redeploy it once.
- `.port` comes from the target's first declared port; declare `ports` on the target.

## Route problems

| Symptom | Cause |
|---|---|
| Route *offline* in **Networking → Routes** | Usually an unverified domain; the reason is shown |
| Gateway `404` | No route matches host + path |
| No HTTP→HTTPS redirect | Add `force-https` first in `middlewares` |
| Route settings vanished after apply | Manifest routes are fully described; omitted fields are cleared |
| Certificate not issued | DNS not pointing at the gateway, or the host isn't under a verified domain |
| `Certificate` (acme) marked failed | Domain unverified or without a DNS provider; retried every 15 minutes, issued once fixed |
| Route serves ACME, not the declared certificate | Not issued yet, doesn't cover a host (`*.example.com` ≠ `example.com`), or hosts span domains with different certificates |

Test before DNS switches: `curl -I --resolve example.com:443:<server-ip> https://example.com/`.

## Apply / GitOps errors

| Error | Meaning |
|---|---|
| `unknown field` / parse error | Strict schema; check the field name and level |
| `unresolvable references: unknown secret "x"` | Typo or missing secret/database/app; `--dry-run` shows all |
| `409` naming resources | Owned by a GitOps project; change its repo (or `--force`, reverted on next sync) |
| `… would relocate its data` | Changing `storageClass`/`location`/`node` of data; delete and recreate deliberately |
| Database version change refused | Use `miabi db upgrade` or a `DatabaseInstance` version bump |
| `NODE_VOLUME_CONFLICT` | `placement.node` differs from a mounted node-local volume's node |
| `INSTANCE_EXISTS` | Name taken; add `adopt: true` to take it over |
| `DATABASE_NAME_TAKEN` | Logical DB name exists on that instance and wasn't created by this manifest |
| Host port pending | Non-privileged workspace; a platform admin must approve |
| External URL label differs | `externalLabel` already taken platform-wide; a generated one was used |
| GitSource *Degraded* | A declared `Job` failed or was skipped; rerun from **Jobs → Declared** |

## Refused requests

| Error | Meaning |
|---|---|
| `503 PLATFORM_MAINTENANCE` | The install is in a maintenance window; `error` is `read_only` (reads work) or `full`. Wait for `Retry-After`; `GET /api/v1/info` shows the window |
| `WORKSPACE_READ_ONLY` / `WORKSPACE_SUSPENDED` | A platform admin restricted the workspace; the message gives the reason |
| `403` naming a scope | The API key lacks that scope (always enforced); use a token with it, don't widen silently |

## Env didn't change

Env, secrets and configs apply at the next deploy (secret rotation and Config edits redeploy automatically).
Check `miabi apps env ls web`; an app's own key overrides the stack's.
