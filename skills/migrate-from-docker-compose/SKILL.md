---
name: migrate-from-docker-compose
description: Move workloads from Docker Compose, docker run, or hand-managed Docker hosts to Miabi — `miabi stacks import` for a quick lift, converting compose.yaml into miabi.io/v1 manifests for GitOps, mapping each Compose key, replacing database containers with managed databases, moving volume data, and adopting running containers with Docker Import. Use when a user has a docker-compose.yml or existing containers.
---

# Migrating from Docker Compose and plain Docker

## Pick a path

| Situation | Path |
|---|---|
| Want it running on Miabi fast | `miabi stacks import` — one app per service, in a new stack |
| Want it in Git, reviewed, reproducible | Convert to manifests (below), then `miabi apply` / GitOps |
| Containers already running on a node Miabi manages | **Docker Import** (console, platform admin): adopt in place, no downtime |

Often: import first to validate, then generate manifests (**App → Settings → GitOps manifest → Generate**).

## Quick lift: `miabi stacks import`

```bash
cd my-project
miabi stacks import --name guestbook            # finds compose.yaml / docker-compose.yml
miabi stacks import -f prod.compose.yaml --env-file prod.env --name guestbook --deploy --wait --strict
```

- The `.env` beside the file fills `${VAR}` and `env_file: .env`; `--env-file` replaces it. Your shell
  environment is **never** read.
- Nothing deploys without `--deploy`. `--strict` exits non-zero if a service was skipped.
- Import only creates stacks: re-running against an existing name returns a conflict. Keep it in sync with
  `miabi apply -f` afterwards.

What it does with each key:

| Compose | Result |
|---|---|
| `image` | App image + tag. `build:`-only services are **skipped** |
| `ports` | Container ports; `"8443:443"` → host-port request needing admin approval (unless privileged) |
| `environment` | Plain env vars — **mark secrets afterwards** |
| `command` | App command |
| named `volumes` | Miabi volume `<stack>-<volume>`, shared by services that mount it |
| anonymous volumes | A volume of their own |
| bind mounts (`./x:/y`) | **Skipped** |
| GPU reservations | GPU request |
| `depends_on`, `healthcheck`, `restart`, `networks`, `secrets`, `deploy`, `labels` | Ignored |

Long-form `ports`/`volumes` (`target:`/`published:`) are refused — rewrite in short form.
Services keep resolving each other by service name.

## Convert to manifests

| Compose | Manifest |
|---|---|
| `services.<name>` | `kind: Application`, `metadata.name: <name>`, `stack: <project>` + one `kind: Stack` |
| `image: x:1.2` | `image: x` + `tag: "1.2"` (or keep `image: x:1.2`) |
| `build:` | `source: { git, ref, path: <context>, build: { method: dockerfile, dockerfile: { file, target, args } } }`, a pipeline, or push the image from CI |
| `command:` | `command: [argv…]` (exec form) |
| `entrypoint:` | `entrypoint: [argv…]`; `entrypoint: ""` or `[]` in Compose (clears it) → `entrypoint: [""]` |
| `environment:` / `env_file:` | `env:`; secrets → vault + `{{ .secrets.x }}` |
| `secrets:` | `Secret` / `SealedSecret` + env reference (or a `Config` if the app needs a file) |
| `ports: ["8080"]` | `ports: [{ container: 8080 }]` |
| `ports: ["80:8080"]` for HTTP | `externalAccess: true` or a `Route` — not a host port |
| `ports: ["5432:5432"]` raw TCP | `publish: true`, `hostPort: 5432` (approval needed) |
| named volume | `kind: Volume` + `mounts: [{ volume, path }]` |
| bind-mounted config file | `kind: Config` + `mounts: [{ config, key, path }]` |
| bind-mounted data dir | `Volume`, then copy data in (below) |
| `healthcheck.test: [CMD-SHELL, …]` | `healthcheck: { type: command, command: "…" }`; prefer `type: http` |
| `depends_on` | Nothing; apps must retry connections. Resource ordering is automatic |
| `restart:` | Nothing; Miabi supervises |
| `networks:` | Nothing; workspace apps resolve by name |
| `deploy.replicas` | `deployment: { runtime: service, replicas }` (needs Swarm) |
| `deploy.resources.limits` / `mem_limit`, `cpus` | `resources: { memory, cpu }` |
| `user:` / `read_only:` / `cap_add`, `cap_drop` | `security.runAsUser` / `readOnlyRootFilesystem` / `capabilities` |
| `labels:` (Traefik) | `Route` + `Middleware` — see `migrate-from-reverse-proxy` |
| `labels:` (other) | `containerLabels:` |
| `postgres`, `mysql`, `mariadb`, `redis`, `mongo` services | `kind: Database` + `{{ .databases.<db>.uri }}` |
| cron container / `ofelia` labels | `kind: CronJob` |
| one-shot `migrate` service (`depends_on: condition: service_completed_successfully`) | `kind: Job` with `runPolicy: beforeRelease` and `timeoutSeconds` |
| `${VAR:-default}` | Resolve before writing; Miabi interpolation is `{{ }}` and only reads Miabi objects |

### Example

```yaml
# compose.yaml
services:
  web:
    image: miabi/guestbook:3.4.0
    ports: ["80:8080"]
    environment:
      DATABASE_URL: postgres://guestbook:secret@db:5432/guestbook
      SESSION_KEY: ${SESSION_KEY}
    volumes: [uploads:/data]
    depends_on: [db]
  db:
    image: postgres:17-alpine
    environment: { POSTGRES_PASSWORD: secret }
    volumes: [pg:/var/lib/postgresql/data]
volumes: { uploads: {}, pg: {} }
```

```yaml
# deploy/guestbook.yaml
apiVersion: miabi.io/v1
kind: Database
metadata: { name: guestbook-db }
spec: { engine: postgres, version: "17-alpine" }
---
apiVersion: miabi.io/v1
kind: Volume
metadata: { name: guestbook-data }
spec: { size: 5Gi }
---
apiVersion: miabi.io/v1
kind: Application
metadata: { name: web }
spec:
  image: miabi/guestbook
  tag: "3.4.0"
  ports: [{ container: 8080, externalAccess: true }]
  healthcheck: { type: http, path: /healthz }
  env:
    DATABASE_URL: "{{ .databases.guestbook-db.uri }}"
    SESSION_KEY: "{{ .secrets.session-key }}"
  mounts: [{ volume: guestbook-data, path: /data }]
```

Ask the user to create `session-key` (`miabi secrets set session-key --from-file -`) or seal it.

## Move the data

- **Volumes:** `docker run --rm -v uploads:/v -v "$PWD":/out alpine tar czf /out/uploads.tgz -C /v .`, then
  `miabi volumes cp` files in, or extract via a one-off `Job` that mounts the volume.
- **Databases:** `pg_dump`/`mysqldump` from the old container, restore into the managed database
  (see `miabi-databases`).
- Stop writes on the old host during the final copy; keep it intact as the rollback.

## Cut over

1. `miabi apply -f deploy/ --dry-run`, then apply and deploy.
2. Verify on the external-access URL.
3. Add `Domain` + `Route`, verify the domain, then switch DNS.
4. Stop the old Compose project only once every host answers.
