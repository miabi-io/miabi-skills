---
name: miabi-overview
description: Core Miabi concepts (workspaces, applications, stacks, locations, releases) and the rules an AI agent follows when operating a Miabi install. Load first whenever a task mentions Miabi, the `miabi` CLI, miabi.io/v1 manifests, or deploying apps to a Miabi server.
---

# Miabi overview

Miabi is the open-source platform for building and operating your own cloud, on servers you choose.
It runs on Docker hosts (one node or a Docker Swarm cluster), across one or more locations, and gives
teams what they wanted from Kubernetes: Git and image deploys, releases and rollbacks, canaries, managed
databases, backups, routing with automatic TLS, GitOps, and multi-tenant workspaces. The pitch:
"Kubernetes is overkill. Docker Compose isn't enough anymore."

## Resource model

| Concept | What it is |
|---|---|
| **Workspace** | The tenant. Owns every resource below; nothing crosses workspaces. Members have roles (Viewer → Owner). |
| **Application** | One deployable workload: a single container (default) or a replicated Swarm service. |
| **Deployment / Release** | Each deploy creates an immutable release; releases are the rollback targets. |
| **Stack** | A group of applications that belong together, with shared env and a shared network. Optional. |
| **Database** | Managed PostgreSQL, MySQL, MariaDB, Redis, MongoDB or libSQL, with credentials and backups. |
| **Volume** | Persistent storage mounted into apps. Node-local by default. |
| **Secret / SealedSecret / Config** | Encrypted values; Configs are file sets mounted read-only. |
| **Route / Middleware / Domain / Certificate** | Gateway routing (hosts + path → app:port), shared policies, verified hostnames, TLS certificates Miabi issues or you import. |
| **Template** | A versioned one-click marketplace package with an inputs form; installed from the console, not applied. |
| **Job / CronJob** | One-off and scheduled commands run in an app's image, env, network and volumes. |
| **Location** | A cluster a workspace may deploy to (name, e.g. `eu-central`). Resources never move between locations by apply. Several locations are **not** high availability: no cross-location replication or failover. |
| **Node** | A Docker host in a cluster, addressed by its node name. |

Apps in a workspace reach each other **by app name** (`http://api:8080`), stack or no stack, as long as
both sit in the same location (and, without Swarm, on the same node).

## Three ways to drive Miabi

| Interface | Use it for |
|---|---|
| `miabi` CLI | Imperative operations: deploy, roll back, logs, env, secrets, volumes, databases. See `miabi-cli`. |
| `miabi.io/v1` manifests | Desired state: `miabi apply -f` once, or a GitOps `GitSource` that keeps it reconciled. See `miabi-manifests`. |
| `miabi mcp` | An MCP server over the same API: read tools by default, deploy/restart/rollback with `--allow-write`. |

Everything goes through the public HTTP API (`/api/v1`) with an API token, so the agent can do exactly
what the token's user and scopes allow — no more.

## Rules for agents

1. **Preview before you change.** Run `miabi apply -f <path> --dry-run` and show the plan before a real
   apply. Never run `--prune` without reviewing a dry run: one-shot prune is **workspace-wide** over
   everything a previous `miabi apply` created.
2. **Confirm destructive actions** with the user: `apps rm`, `db rm`, `volumes rm`, `delete -f`,
   `rollback`, `volumes backups restore`, `--prune`, `--force`, and anything that stops an app.
3. **Never surface secret values.** Don't run `secrets reveal`, `db credentials` or
   `db databases connection` unless the user asks for that value. Pass values with `--from-file` or
   stdin, never `--value` (shell history).
4. **Never commit plaintext secrets.** In Git, use `SealedSecret` (`miabi secrets seal`) or a
   `{{ .secrets.name }}` reference to a vault entry created out of band.
5. **Respect GitOps ownership.** An apply that touches a resource a GitOps project owns fails with
   `409`. Change the project's repository instead of using `--force`, which the next sync reverts.
6. **Prefer least privilege.** Run as a workspace **service account** (its own role and API key, named
   in the audit log), not a person's token. Read-only work: `--scopes read`. CI: a deploy-scoped token
   bound to one app. MCP: start without `--allow-write`.
7. **Don't guess fields.** Manifests are strictly parsed; an unknown key is an error. Check
   `miabi-manifests` (or the JSON schema at `https://docs.miabi.io/schema/miabi.io-v1.schema.json`).
8. **Use `-o json`** when you need to parse CLI output.

## Which skill next

| Task | Skill |
|---|---|
| Run commands, authenticate, CI deploys | `miabi-cli` |
| Write or review manifests | `miabi-manifests` |
| Ship an app (image or Git), ports, health checks, rollouts | `miabi-deploy` |
| Secrets, sealed secrets, config files, env | `miabi-secrets-config` |
| Databases, backups, upgrades | `miabi-databases` |
| GitOps repos, pipelines, GitHub Actions | `miabi-gitops-cicd` |
| A deploy failed / app unreachable | `miabi-troubleshooting` |
| Package an app as a one-click template, or submit one | `miabi-marketplace-templates` |
| Coming from Docker Compose or plain Docker | `migrate-from-docker-compose` |
| Coming from Kubernetes / Helm / Argo CD | `migrate-from-kubernetes` |
| Coming from Traefik, Caddy or nginx | `migrate-from-reverse-proxy` |

Written for Miabi 1.10.37. `GET /api/v1/info` (no sign-in) reports a server's version; a newer field is
refused by an older server, so check before relying on one.

Docs: https://docs.miabi.io
