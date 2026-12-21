---
name: miabi-gitops-cicd
description: Set up continuous delivery to Miabi — GitOps projects (GitSource, sync/prune/self-heal, nested app-of-apps), repository layout for multiple environments, sealed secrets in Git, Miabi pipelines (.miabi/pipeline.yaml), the miabi-io/deploy-action GitHub Action, and deploy tokens. Use when wiring a repo or CI system to Miabi.
---

# GitOps and CI/CD

## Choose a model

| Model | Who pushes | Use when |
|---|---|---|
| CI deploys an image tag | Your CI calls `miabi apps deploy --tag` | Existing CI, simplest |
| Miabi pipeline | Push to repo → Miabi runs `.miabi/pipeline.yaml` | No external CI; build + test + deploy in Miabi |
| GitOps (pull) | Miabi watches a repo path of manifests | Desired state in Git, audited promotion |
| One-shot apply | `miabi apply -f` from CI or a laptop | Declarative without a long-lived source |

They combine: GitOps for infrastructure (databases, routes, secrets), CI or pipelines for app image tags.

## Repository layout (GitOps)

```
gitops/
  environments/
    staging/     app.yaml db.yaml routes.yaml secrets.yaml   # SealedSecrets sealed for the staging workspace
    production/  app.yaml db.yaml routes.yaml secrets.yaml   # pinned digests; promotion = a commit
```

`https://github.com/miabi-io/examples.git` follows this layout under `gitops/environments/` (with only
`app.yaml` per environment).

Each environment is a workspace with its own `GitSource` pointing at its directory. There is no overlay
engine: keep each env's files complete (duplication is acceptable), or generate them in CI.
Sealed secrets are bound to one workspace, so seal once per environment.

```yaml
apiVersion: miabi.io/v1
kind: GitRepository
metadata: { name: miabi-examples }
spec:
  url: https://github.com/miabi-io/examples.git
  auth: token
  secretRef: github-token          # a SealedSecret holding a read-only token
---
apiVersion: miabi.io/v1
kind: GitSource
metadata: { name: examples-production }
spec:
  repository: miabi-examples
  ref: main
  path: gitops/environments/production
  syncPolicy: auto                 # 3-minute sweep; manual = only when asked
  prune: true
  requireSealedSecrets: true
  deletePolicy: orphan             # deleting the project leaves resources running
```

Bootstrap: `miabi apply -f bootstrap.yaml` with the two documents above. A GitSource committed to a
watched repo becomes a nested project (up to three levels).

Resources a GitOps project owns are read-only elsewhere: `miabi apply` against them returns `409`.

## Miabi pipelines

A pipeline lives in `.miabi/pipeline.yaml` (also `.yml` or `pipelines.yaml`) and reaches Miabi one of two ways:

- **Adopted by a Git app** when the app is created: deploying the app runs the pipeline.
- **Created from a repository** on the Pipelines page (Miabi 1.10.32+): pick a registered repository and
  branch. With **Keep in sync** (default) it stays repository-owned; off, the file is copied once and
  edited in Miabi from then on. A pipeline bound to a repository and not to an app builds and pushes
  an image; a `deploy` step is refused.

A repository-owned pipeline can't be edited in Miabi: Miabi re-reads the file before every run and on
each push to its branch, so change it in Git (or disable the pipeline when a commit breaks it). A
platform admin can turn repository pipelines off install-wide.

```yaml
apiVersion: miabi.io/v1
kind: Pipeline
metadata: { name: web }
on:
  push: { branches: [main] }
  manual: true
env:
  NPM_TOKEN: ${{ secrets.NPM_TOKEN }}
steps:
  - name: test
    image: node:22
    run: npm ci && npm test
  - name: build
    uses: build                # builds, pushes, captures the digest
  - name: deploy
    uses: deploy               # deploys that digest; needs a pipeline bound to an app
```

`miabi pipeline run web --branch main`, `miabi pipeline rerun <id>`. Version policies can tag images
semantically (`MIABI_VERSION`).

## GitHub Actions

```yaml
- uses: miabi-io/deploy-action@v1
  with:
    app: web
    tag: ${{ github.sha }}
    server: ${{ vars.MIABI_SERVER }}
    token: ${{ secrets.MIABI_TOKEN }}
    # wait: true (default) blocks until the rollout ends and fails the job if it fails; timeout: 10m
```

Any other CI: `docker run --rm -e MIABI_SERVER -e MIABI_TOKEN miabi/cli:latest apps deploy web --tag "$SHA" --wait`.

## Tokens

- CI: a **deploy-scoped** token bound to one workspace and one app.
- CI that only publishes images to the built-in registry: a **registry-only** key (untick Read) with
  `registry_write` (pull and push). `registry_read` pulls; `registry_delete` also deletes tags and
  repositories, and a `miabi registry` cleanup job needs Read as well. Scopes are always enforced.
- GitOps repo credential: a read-only Git token, sealed.
- Never a personal admin token in CI.

## Declarative applies from CI

```bash
miabi apply -f gitops/environments/staging --dry-run   # post the plan on the PR
miabi apply -f gitops/environments/staging     # on merge
```
