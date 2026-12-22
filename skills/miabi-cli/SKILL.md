---
name: miabi-cli
description: Reference for the `miabi` command-line tool — install, login and contexts, workspace/app binding, app lifecycle (create, deploy, rollback, logs, env), volumes, databases, secrets, configs, stacks, apply/delete, sorting and pins, the container registry, host maintenance windows, the MCP server, and CI usage. Use when running or scripting miabi commands.
---

# miabi CLI

A standalone Go binary that talks to the Miabi HTTP API (except `setup`, `upgrade` and `system …`,
which operate the host through its Docker socket and need root). Source: https://github.com/miabi-io/cli

## Install

```bash
brew install miabi-io/tap/miabi                                   # macOS / Linux
irm https://raw.githubusercontent.com/miabi-io/cli/main/install.ps1 | iex   # Windows PowerShell
docker run --rm -e MIABI_SERVER -e MIABI_TOKEN miabi/cli:latest whoami      # no install (CI)
```

## Authenticate

```bash
export MIABI_SERVER="https://miabi.example.com"
export MIABI_TOKEN="mb_…"                 # console: Developers → API Keys
miabi whoami                              # identity, scopes, active workspace/app

miabi login --server https://miabi.example.com          # browser flow (password or SSO)
miabi login --no-browser                                # paste a token instead
miabi login --context prod-ro --scopes read             # read-only context
```

Resolution order: flags → env (`MIABI_SERVER`, `MIABI_TOKEN`, `MIABI_CONTEXT`) → `~/.miabi/config.yaml`.
Scopes are `read`, `write`, `deploy`; a login token never carries `admin`. The server always enforces a
key's scopes: a `403` naming a scope means the token lacks it, not that the user does. Private CA:
`--certificate-authority <bundle>` (or `MIABI_CA`).

```bash
miabi context ls | current | use <name> | delete <name>    # alias: ctx
miabi --context prod apps ls                               # one-off override
miabi workspace ls | show | switch <name>                  # alias: ws
miabi use web          # bind a default app; app commands then need no argument
miabi use --clear
```

## Applications (`apps`, alias `app`)

```bash
miabi apps ls
miabi apps create web --image miabi/guestbook --tag 3.4.0 --port 8080
miabi apps create web --git-repo https://github.com/miabi-io/guestbook --git-ref main --build-method auto
miabi apps deploy web --tag "$GIT_SHA" --wait            # exits non-zero if the rollout fails
miabi apps deploy web --strategy canary --wait
miabi apps status web [--deployment 12]
miabi apps deployments web                                # NUMBER column addresses a deployment
miabi apps logs web --tail 200 [--follow]
miabi apps logs web --deployment 12                       # build/deploy log of one deployment
miabi apps releases web
miabi apps rollback web --to-previous --wait              # or --to <version>
miabi apps start|stop|restart web
miabi apps env ls web                                     # secret values masked
miabi apps env set web LOG_LEVEL=debug
miabi apps env set web API_KEY --from-file key.txt --secret
miabi apps env import web --from-file .env [--secret]
miabi apps set-source web --image miabi/guestbook --tag 3.4.0
miabi apps rm web --yes
```

Env changes take effect at the **next deploy**.

## Declarative

```bash
miabi apply -f stack.yaml --dry-run     # plan only
miabi apply -f deploy/                  # every .yaml/.yml under the directory
miabi apply -f https://…/stack.yaml     # fetched without your credentials
miabi apply -f stack.yaml --prune       # also delete what apply created and the bundle no longer names
miabi delete -f stack.yaml [--dry-run]  # delete exactly what the bundle names
```

## Stacks (Docker Compose import)

```bash
miabi stacks import [-f compose.yaml] [--name guestbook] [--location eu] [--env-file prod.env] [--deploy --wait] [--strict]
miabi stacks ls
miabi stacks get guestbook
miabi stacks deploy guestbook [--outdated] [--wait]
```

## Data

```bash
miabi db ls | engines | get <db> | logs <db> | start|stop|restart <db>
miabi db create guestbook --engine postgres --version 17-alpine
miabi db databases create guestbook app_prod --app web
miabi db link guestbook app_prod --app web [--prefix ANALYTICS] # injects DB_URL, DB_HOST, …
miabi db backup guestbook --wait
miabi db upgrade guestbook --to 17 [--stop-apps]

miabi volumes ls | get <v> | create <v> --size-mb 5120
miabi volumes attach web-data --path /data --app web
miabi volumes cp ./seed.sql web-data:/seed.sql            # upload; reverse the args to download
miabi volumes backups run web-data --wait

miabi secrets ls | get <n> | usage <n>
miabi secrets set API_KEY --from-file api.key             # create or rotate
miabi secrets seal API_KEY --from-file api.key >> secrets.yaml
miabi configs set prom-conf --from-file prometheus.yml [--merge]
```

## Lists, sorting and pins

```bash
miabi routes ls | domains ls | jobs ls | cronjobs ls     # read-only; change them with manifests
miabi jobs runs [--app web]                              # newest first, at most 200
miabi apps ls --sort status                              # failing, then busy, stopped, running
miabi apps ls --sort -last_deployed_at                   # "-" sorts descending
miabi pin app web | miabi unpin app web | miabi pin ls   # app, database, volume or stack; 10 per workspace
```

`--sort` works on `apps`, `db`, `volumes`, `stacks`, `secrets`, `domains` and `jobs runs`; an unknown
field is refused and the error lists the valid ones.

## Container registry

```bash
miabi registry ls                                    # repositories, tag counts, sizes
miabi registry usage                                 # storage used and quota
miabi registry tags ls api                           # digest, size, build time, in use
miabi registry tags rm api --keep 5                  # or named tags, or --older-than 30d; add --dry-run
miabi registry rm old-api --yes                      # whole repository; workspace admin
```

Deleting removes images, not tags: every tag on the same image goes with it. `tags rm` previews first
and skips images in use. Treat it as destructive and confirm with the user.

## Pipelines

```bash
miabi pipeline ls
miabi pipeline run web --branch main
miabi pipeline rerun <run-id>
```

## MCP server for agents

```bash
claude mcp add miabi -- miabi mcp                  # read-only tools
claude mcp add miabi -- miabi mcp --allow-write    # + deploy, restart, start/stop, rollback, alerts, backups
miabi mcp --http 127.0.0.1:8765                    # HTTP transport; bind to loopback only
```

Pair a read-only server with a `--scopes read` context so the limit holds at the token too.

## Global flags

`-o table|json|yaml` (or `--json`), `-w/--workspace`, `--context`, `--wait`, `--timeout`, `--yes`,
`--verbose` (logs HTTP requests to stderr), `--no-color`.

## CI

GitHub Actions: `miabi-io/deploy-action` (see `miabi-gitops-cicd`). Any other CI:
`docker run --rm -e MIABI_SERVER -e MIABI_TOKEN miabi/cli:latest apps deploy web --tag "$SHA" --wait`.
Raw API: `POST /api/v1/workspaces/{workspace}/apps/{app}/deploy` with `{"tag": "…"}` — it does not wait
and is not idempotent.

## Host operation (root, on the Miabi server)

`miabi setup`, `miabi upgrade [--version x.y.z]`, `miabi system status|apply|restart|backup|restore|env`.
Before CLI 0.23.0 these were `miabi stack …`. `system setup` and a whole-stack `system upgrade` take
`--env KEY=VALUE`, `--env-file PATH`, `--gateway-env`, `--allow-env` and `--license-file`; unknown names
are refused. `system upgrade --maintenance` holds the platform in maintenance during the rollout.

A whole-stack `system upgrade` (no component, `--version` or `--image`) also moves the gateway image
and the manifest's `runnerImage` forward to the versions tested with the target release; both show in
the rollout plan. Only official `miabi/runner:<x.y.z>` and `jkaninda/goma-gateway:<x.y.z>` pins move:
`:latest`, digests, mirrors and newer hand-set pins stay. `runnerImage` only sets the version the
**Add runner** command installs; existing runners upgrade on their machine with
`curl -fsSL https://get.miabi.io/runner | sudo bash -s -- --upgrade`. Up to Miabi 1.10.37 the runner
pin never moved, so an older install shows an old `--version` in the Add runner command.

```bash
sudo miabi system maintenance status
sudo miabi system maintenance start --level read_only --ends-in 30m -m "Upgrading the database"
sudo miabi system maintenance schedule --at 2h --notice 24h --level full   # Enterprise
sudo miabi system maintenance end            # or: cancel <id>
```

Starting or ending maintenance affects every workspace on the install: confirm with the user first.
