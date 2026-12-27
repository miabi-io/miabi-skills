---
name: miabi-deploy
description: Ship an application on Miabi — from a registry image or a Git repository, exposing it (external access, custom domain route, host port), health checks, rollout strategies (recreate, rolling, canary), Swarm replicas and placement, jobs for migrations, releases and rollback. Use when deploying or changing how an app runs.
---

# Deploying applications

## Pick a source

| Source | When | Imperative | Declarative |
|---|---|---|---|
| Image | CI already builds and pushes | `miabi apps create web --image miabi/guestbook --tag 3.4.0 --port 8080` | `spec.image` + `tag` (or `digest`) |
| Git | Let Miabi build (Dockerfile or buildpacks) | `miabi apps create web --git-repo https://github.com/miabi-io/guestbook --build-method auto` | `spec.source` |
| Pipeline | Tests, scans, versioning before deploy | console → Pipelines | `.miabi/pipeline.yaml` in the repo (not a `miabi apply` kind) |
| Marketplace | Off-the-shelf software | console → Marketplace | A marketplace `template.yaml` (not a `miabi apply` kind; see `miabi-marketplace-templates`) |

Private images need a `Registry` credential (`spec.registry`). Private Git repos need a `GitRepository`
with `auth: token` (`source.repository`).

## Expose it

| Need | How |
|---|---|
| Other apps only | Declare `ports`; siblings reach `http://<app>:<port>` |
| Quick public HTTPS URL | `externalAccess: true` → `<label>.<cluster base domain>`; `externalLabel` pins the label |
| Your own hostname | `Route` (hosts → app:port, ACME TLS by default) + verified `Domain` |
| Raw TCP/UDP | `publish: true` (+ `hostPort`); outside privileged workspaces an admin approves it |

Mark one port `primary: true` when an app has several. Add `force-https` first in a route's middlewares
(Miabi doesn't redirect to HTTPS on its own).

## Health checks — make rollouts safe

```yaml
healthcheck:
  type: http          # GET path on the primary port; 2xx/3xx = healthy
  path: /healthz
  startPeriodSeconds: 20
```

With `http` or `command`, a rolling deploy waits for the new release to be healthy before moving traffic;
a release that never turns healthy fails the deploy and the old one keeps serving. The default `image`
uses the image's own `HEALTHCHECK` and doesn't gate. Use `type: none` for workers built from a web image.
`http` needs nothing in the image for `container` apps (Miabi injects a probe); services and read-only
root filesystems need `curl`, `wget` or `bash` in the image.

## Rollout strategy

`deployment.strategy`: `rolling` (default), `recreate` (apps holding an exclusive lock, e.g. SQLite on a
volume), `canary` (needs a running release; weights tuned in the console). Omit the field in a manifest
to keep the console's setting.

## Scale and placement

```yaml
deployment:
  replicas: 3            # containers Miabi spreads over the location's nodes
  update: { parallelism: 1, delaySeconds: 10 }
placement:
  constraints: [node.labels.disk==ssd]
```

Replicas are containers run by Miabi unless `runtime: service` hands them to Docker Swarm, which needs a
location that runs a swarm. Several replicas can't publish a host port or mount a node-local volume; use
a route, and shared storage (NFS/CIFS or a shared storage class). `miabi apps scale web 3` changes the
count at once, and `miabi apps replicas web` shows where each one runs.

## Database migrations

```yaml
kind: Job
metadata: { name: migrate }
spec:
  app: web
  command: ["./web", "migrate", "up"]
  runPolicy: beforeRelease   # runs in each deploy's new image before the release starts
  timeoutSeconds: 600        # required: the deploy waits for it
  backoffLimit: 1            # retries inside the same deploy
```

`beforeRelease` fails the deploy when the Job fails, and the current release keeps serving. It runs
once per deployment (never per replica or restart), on every new release including env-only
redeploys, and rollbacks and canary promotions skip it; applying the Job itself runs nothing. Keep
migrations idempotent and compatible with the release still serving. Its time budget is capped
(field limits in `miabi-manifests`).
Console equivalent: the app's **Settings → Pre-release command**.

`onRelease` runs after traffic moves and can't stop a release: use it for cache warmers or
reindexing. `onChange` for one-off fixes, `once` for seeds.

## Deploy, watch, roll back

```bash
miabi apps deploy web --tag 1.5.0 --wait          # non-zero exit on failure
miabi apps status web
miabi apps logs web --deployment <n>              # build/deploy log
miabi apps rollback web --to-previous --wait      # confirm with the user first
```

## Variables Miabi injects

`MIABI_APP_NAME`, `MIABI_WORKSPACE_NAME`, `MIABI_RELEASE`, `MIABI_VERSION`, `MIABI_COMMIT`, `MIABI_IMAGE_DIGEST`,
`MIABI_PORT`, `MIABI_INTERNAL_URL`, `MIABI_PUBLIC_URL`, `MIABI_LOCATION`, `MIABI_NODE`, `MIABI_REPLICA`,
`MIABI_CPU_LIMIT`, `MIABI_MEMORY_LIMIT_MB`, … Unset when empty; the app's own variables win; `miabiEnv: false`
turns them off.

## Environments

Variables belong to an application, not to a stage. Use one workspace (or one app) per environment and
apply the same manifests to each; promote by bumping `tag`/`digest`.
