# Miabi Skills

Agent skills for [Miabi](https://miabi.io) — the open-source platform for building and operating your own cloud.

These skills teach AI agents (Claude Code, Cursor, Copilot, Codex, …) to operate Miabi correctly: deploy
and configure applications, write `miabi.io/v1` manifests, set up GitOps and CI, diagnose failures, and
migrate existing workloads from Docker Compose, Kubernetes, Traefik, Caddy and nginx.

Each skill is a folder with a `SKILL.md`: YAML frontmatter (`name`, `description`) that tells the agent
when to load it, followed by focused reference material.

## Miabi version

The skills match **Miabi 1.10.37**, and the plugin version follows the Miabi release it was checked
against. Most of the content holds for older servers; a feature newer than the server you run
(`GET /api/v1/info` reports its version) is refused, not ignored, because manifests are strictly parsed.

## Skills

| Skill | Use it for |
|---|---|
| [miabi-overview](skills/miabi-overview/) | Concepts, resource model, and the safety rules agents follow. Start here |
| [miabi-cli](skills/miabi-cli/) | The `miabi` CLI: login, contexts, apps, data, apply, registry, sorting and pins, maintenance, MCP, CI |
| [miabi-manifests](skills/miabi-manifests/) | Writing and applying `miabi.io/v1` manifests; [full field reference](skills/miabi-manifests/references/kinds.md) |
| [miabi-deploy](skills/miabi-deploy/) | Image and Git deploys, exposure, health checks, strategies, replicas, migrations, rollback |
| [miabi-secrets-config](skills/miabi-secrets-config/) | Vault, secret references, SealedSecrets, Config files, env |
| [miabi-databases](skills/miabi-databases/) | Managed databases, shared instances, wiring, backups, upgrades, data import |
| [miabi-gitops-cicd](skills/miabi-gitops-cicd/) | GitSource, repo layout per environment, pipelines, GitHub Actions, tokens |
| [miabi-troubleshooting](skills/miabi-troubleshooting/) | Failed deploys, unreachable apps, offline routes, apply errors, maintenance and scope refusals |
| [miabi-marketplace-templates](skills/miabi-marketplace-templates/) | Writing a one-click marketplace template, testing it, and submitting it to the catalog |
| [migrate-from-docker-compose](skills/migrate-from-docker-compose/) | `miabi stacks import`, Compose → manifests, Docker Import, data moves |
| [migrate-from-kubernetes](skills/migrate-from-kubernetes/) | Kubernetes / Helm / Argo CD → Miabi comparison and conversion |
| [migrate-from-reverse-proxy](skills/migrate-from-reverse-proxy/) | Traefik labels, Caddyfiles, nginx → Routes and Middlewares |

## Install

### Claude Code (plugin)

```text
/plugin marketplace add miabi-io/miabi-skills
/plugin install miabi-skills@miabi
```

### Claude Code (local clone)

```text
/plugin marketplace add /path/to/miabi-skills
/plugin install miabi-skills@miabi
```

### Claude Code (project skills)

```bash
git clone https://github.com/miabi-io/miabi-skills.git /tmp/miabi-skills
mkdir -p .claude/skills && cp -R /tmp/miabi-skills/skills/* .claude/skills/
```

### Other agents

Copy the `SKILL.md` files you need into the agent's context or rules directory (`AGENTS.md`,
`.cursor/rules/`, …). Each file stands alone.

## Pair with the Miabi MCP server

Skills carry the knowledge; [`miabi mcp`](https://docs.miabi.io/docs/cicd/mcp) gives the agent live, typed
access to your install under your own token and RBAC:

```bash
claude mcp add miabi -- miabi mcp                 # read-only
claude mcp add miabi -- miabi mcp --allow-write   # also deploy, restart, roll back
```

Give the agent a workspace **service account** with the narrowest role and scopes that fit the job.

## Quality checks

| Check | Command | CI |
|---|---|---|
| Structure + schema | `make validate` | [validate.yml](.github/workflows/validate.yml): every push and PR, plus weekly |
| Evals | `make evals` (`make eval-smoke` for one cheap pass) | [evals.yml](.github/workflows/evals.yml): manual, or PRs labelled `run-evals` |

`make validate` (needs `pip install -r scripts/requirements.txt`) checks that:

- each skill's frontmatter `name` matches its folder and it has a description
- every skill is listed in the README and SKILLS.md
- relative links resolve
- no private hosts or tokens appear
- every `miabi.io/v1` example, including the spec fragments in `references/kinds.md`, passes the published
  [schema](https://docs.miabi.io/schema/miabi.io-v1.schema.json)

The weekly run catches a Miabi release whose schema breaks an example nobody edited.

[Evals](evals/) are `claude plugin eval` cases. Each case sends a realistic user request and grades three things:
whether the right skill fired, regex checks (the expected fields are present and invented ones absent),
and an LLM rubric. The eval workflow needs an `ANTHROPIC_API_KEY` repository secret. A full run (16 cases × 3 runs,
plus the no-plugin baseline) costs a few dollars.

## Contributing

Marketplace templates are not contributed here: they go through the issue forms of
[miabi-io/marketplace](https://github.com/miabi-io/marketplace), described in the
[miabi-marketplace-templates](skills/miabi-marketplace-templates/) skill. To improve a skill:

1. Create `skills/<name>/SKILL.md` with `name` and a `description` that says **when** to use it.
2. Keep `SKILL.md` short and move long tables to `references/`.
3. Every field, flag and command must exist in the current Miabi release: check the
   [manifest reference](https://docs.miabi.io/docs/cicd/manifest-reference) and `miabi --help`.
4. Add the skill to this README and to [SKILLS.md](SKILLS.md).
5. Add at least one eval case (`claude plugin eval init --bare <name>`) whose prompt doesn't name the skill,
   with a `tool_used: Skill` grader (`arm: both`) so its trigger is tested.
6. Run `make validate` and `make eval-smoke CASE=<name>`.

## License

MIT
