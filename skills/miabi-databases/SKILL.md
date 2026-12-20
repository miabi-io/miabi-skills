---
name: miabi-databases
description: Managed databases on Miabi — PostgreSQL, MySQL, MariaDB, Redis, MongoDB, libSQL; Database vs DatabaseInstance manifests, shared and dedicated instances, connecting apps (interpolation or db link), backups, recovery points, version upgrades, and importing existing data. Use for any database provisioning, wiring or backup task.
---

# Databases

Miabi provisions a database **instance** (a server container) and **logical databases** on it, each with
its own credentials. Prefer a managed `Database` over running a database image as an app: you get
credentials management, backups, upgrades and attachment to the apps that use it.

## Declare one

```yaml
apiVersion: miabi.io/v1
kind: Database
metadata: { name: guestbook-db }
spec:
  engine: postgres             # postgres | mysql | mariadb | redis | mongodb | libsql
  version: "17-alpine"
  instance: auto               # reuse a compatible instance, else provision one
  backup: { schedule: daily, retention: { keep: 7, days: 30 } }
```

| `instance` | Behaviour |
|---|---|
| `auto` | Reuse same engine + version, else dedicated |
| `dedicated` | Always a new instance (forced for Redis) |
| `shared` | Must share an existing instance |
| `{ type, name }` | Target a named instance, e.g. one `DatabaseInstance` per location for many stacks |

Stating `resources` (`memory`, `cpu`) gives the database its own instance. Redis and libSQL are always
`Database`, never `DatabaseInstance`.

## Shared instance on purpose

```yaml
kind: DatabaseInstance
metadata: { name: pg-main }
spec: { engine: postgres, version: "17-alpine", resources: { memory: 2Gi, cpu: "1" } }
---
kind: Database
metadata: { name: billing-db }
spec: { engine: postgres, instance: { type: shared, name: pg-main } }
```

Take over a console-created instance with `adopt: true`; removing the manifest later releases it, never deletes it.

## Connect an app

```yaml
env:
  DATABASE_URL: "{{ .databases.guestbook-db.uri }}" # also .host .port .user .password .name
  REPORTING_URL: "{{ .databases.guestbook-db.readonly_uri }}" # with readOnlyUser: true (PostgreSQL)
```

Or imperatively: `miabi db link guestbook app_prod --app web [--prefix ANALYTICS]` injects `DB_URL`, `DB_HOST`,
`DB_PORT`, … (Redis: `REDIS_*`); `--env url=SPRING_DATASOURCE_URL` renames one. The app and its database
must be in the same location.

## Backups and restores

```bash
miabi db backup guestbook --wait              # on demand
```

Scheduled backups via `spec.backup`; they go to the workspace backup target and honour its encryption
settings. Enterprise `recoveryPoints` on a `DatabaseInstance` back up every database on it as one set
(S3 target required). Redis data is covered by a volume backup instead.

## Upgrades

Changing `engine` or `version` on a `Database` is refused (it would recreate data). Upgrade the instance:

```bash
miabi db upgrade guestbook --to 17 [--stop-apps]
```

or change `version` on a `DatabaseInstance` (in-place or dump-and-restore; no downgrades).

## Importing existing data

1. Declare the `Database` and apply.
2. Dump from the source with the engine's own tool (`pg_dump -Fc`, `mysqldump`, `mongodump`).
3. Restore with the matching client, either from your machine (see the docs' "Connecting from your machine")
   or from a one-off `Job` in an app that has the client and the dump on a volume (`miabi volumes cp`).
4. Point the app at `{{ .databases.<db>.uri }}` and deploy.

Fetching admin credentials (`miabi db credentials`) is sensitive: do it only when the user asks.
