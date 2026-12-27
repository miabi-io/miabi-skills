---
name: miabi-manifests
description: Write, review and apply Miabi `miabi.io/v1` manifests (Application, Stack, Database, DatabaseInstance, Volume, Secret, SealedSecret, Config, Registry, GitRepository, GitSource, Middleware, Route, CronJob, Job, Domain, Certificate, Project) — document shape, interpolation, what converges, immutable fields, prune. Use whenever producing or editing Miabi YAML.
---

# Miabi manifests

One schema drives `miabi apply`, GitOps, the apply API and the Terraform provider.
**Parsing is strict: an unknown key is an error.** Full per-kind fields: [references/kinds.md](references/kinds.md).
JSON schema (for editor validation): `https://docs.miabi.io/schema/miabi.io-v1.schema.json`.

```yaml
# yaml-language-server: $schema=https://docs.miabi.io/schema/miabi.io-v1.schema.json
apiVersion: miabi.io/v1      # the only accepted value
kind: Application
metadata:
  name: web                  # [a-z0-9-], unique per kind in the workspace; a Domain uses its hostname
spec:                        # kind-specific
  image: nginx:1.27-alpine
```

- Many documents per file (`---`), many files per directory; all form one bundle.
- **The workspace is never in the manifest** — it comes from the apply target, so one file serves
  staging and production.
- Ordering is automatic (volumes/secrets → databases/stacks → apps → routes/jobs).

## A typical bundle

```yaml
apiVersion: miabi.io/v1
kind: Database
metadata: { name: guestbook-db }
spec: { engine: postgres, version: "17-alpine" }
---
apiVersion: miabi.io/v1
kind: Secret
metadata: { name: session-key }
spec: { generate: true, length: 48 }
---
apiVersion: miabi.io/v1
kind: Volume
metadata: { name: uploads }
spec: { size: 5Gi }
---
apiVersion: miabi.io/v1
kind: Application
metadata: { name: web }
spec:
  image: miabi/guestbook
  tag: "3.4.0"
  ports:
    - { name: http, container: 8080 }
  healthcheck: { type: http, path: /healthz }
  env:
    DATABASE_URL: "{{ .databases.guestbook-db.uri }}"
    SESSION_KEY: "{{ .secrets.session-key }}"
    PUBLIC_URL: "{{ .applications.web.public_url }}"
  mounts:
    - { volume: uploads, path: /data }
  resources: { memory: 512Mi, cpu: "0.5" }
---
apiVersion: miabi.io/v1
kind: Job
metadata: { name: guestbook-migrate }
spec:
  app: web
  command: ["migrate"]
  runPolicy: beforeRelease
  timeoutSeconds: 600
---
apiVersion: miabi.io/v1
kind: Route
metadata: { name: guestbook }
spec:
  hosts: [guestbook.example.com, www.guestbook.example.com]
  app: web
  port: http
  middlewares: [force-https, redirect-to-apex, compression]
```

## Interpolation

Rendered in Application/Stack `env`, Registry `password`, Middleware `rule` and Config file contents.

| Reference | Value |
|---|---|
| `{{ .databases.<db>.uri }}` | Also `.url`, `.host`, `.port`, `.user`, `.password`, `.name`; `.readonly_*` with `readOnlyUser` |
| `{{ .applications.<app> }}` | Internal URL `http://<app>:<port>`; also `.host`, `.port`, `.scheme` |
| `{{ .applications.<app>.public_url }}` | Custom domain or external URL; also `.public_host`, `.external_url`. `env` only, no pipes. `.apps` is an alias |
| `{{ .secrets.<name> }}` | In `env`: stored as a vault reference, resolved at deploy (rotation redeploys). Elsewhere: resolved at apply |
| `${{ secrets.NAME }}` | The runtime form; accepted as-is in `env`, and in Registry `password` (read at every pull) |

Helpers: `randAlphaNum`, `randHex`, `base64`, `default`, `lower`, `upper`. An unresolvable reference is a
hard error. A secret passed through a function is resolved at apply time (no auto-rotation).

## What converges

- **Diffed:** image, tag, digest, source, command, registry, resources, non-secret env, labels, `security`, port exposure.
- **Only when stated** (omitted = keep console value): `deployment`, `placement`, `healthcheck` fields,
  `stack`, `ports`, `miabiEnv`, `reconcile`, CronJob `suspend`, Stack `env`, Database `backup`/`resources`/`readOnlyUser`.
- **Not diffed:** `mounts` — written on the next apply that updates the app for another reason.
- **Never diffed:** secret values (write-only).
- **Route is the exception:** a Route in a manifest is fully described by it — an omitted field (`rewrite`,
  `maintenance`, `middlewares`) is cleared. Copy an existing route's settings before managing it in Git.

## Immutable — changing these fails the apply

- `placement.location` of anything; `placement.node` of a Volume, Database or DatabaseInstance.
- Volume `storageClass`; Volume `size` may only grow.
- Database `engine`/`version` (use `miabi db upgrade`); `instance.name` once created.
- CronJob `app`; GitSource / Stack `metadata.name`.
- A container app's `placement.node` after its first deploy.

## Validation gotchas

- `image` xor `source`. A tag in `image` must match `tag` if both are set.
- `secretEnv` keys must also be in `env` (only for literal sensitive values; references need none).
- Mounts: exactly one of `volume`/`config`; both must be declared in the bundle; `key`/`mode` only on configs; paths absolute.
- Only `deployment.runtime: service` makes an app a Swarm service; omitted, a new app runs as containers,
  also with `replicas` above 1. `deployment.update` and `placement.constraints` on a new app need
  `replicas` above 1 or `runtime: service`.
- `Stack` named by `spec.stack` must be in the same bundle; `Route.app` must be an Application in the bundle.
- `Registry`, `Middleware` and `GitRepository` names may resolve to existing workspace objects.
- A `Certificate` sets exactly one of `acme` and `import`; an imported one names its key with
  `keySecretRef` (a Secret or SealedSecret), never inline. A `Domain` can't combine `tls.certificate` with
  `mode: acme`.
- A `Secret` and a `SealedSecret` can't share a name.

## Apply workflow

```bash
miabi apply -f deploy/ --dry-run     # plan + checks every {{ }} reference
miabi apply -f deploy/
miabi apply -f deploy/ --prune       # destructive; review the dry run first
```

Prune only deletes resources labelled `managed-by: apply`/`gitops`; never console-created ones, and never
Secrets, Configs, Middlewares or Domains. A pruned Certificate is detached first and kept while anything
else still serves it. One-shot `--prune` spans **every** prior `miabi apply` in the
workspace, not just this bundle.

Start from what exists: **App → Settings → GitOps manifest → Generate** exports a console-created app.
