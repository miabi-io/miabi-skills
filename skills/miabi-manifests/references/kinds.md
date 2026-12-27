# miabi.io/v1 kinds — field reference

Condensed from https://docs.miabi.io/docs/cicd/manifest-reference. Values shown are examples; comments
note defaults and constraints.

| Kind | Applied | Purpose |
|---|---|---|
| Volume, Secret, SealedSecret, Config, Middleware, Domain, DatabaseInstance | 1st | Foundations |
| Stack, Database, Registry, GitRepository, Certificate | 2nd | Groups and dependencies |
| Application, GitSource | 3rd | Workloads, GitOps projects |
| Route, CronJob, Job | 4th | Things that point at apps |
| Project | — | Organisational wrapper; children flattened |

## metadata

`name` (required), `labels` (stored on Application and Registry only; `miabi.io/` keys stripped),
`annotations` (free text). Omit `uid`.

## Application

```yaml
spec:
  image: ghcr.io/miabi-io/guestbook   # xor source
  tag: "3.4.0"                     # default: tag in image, else latest
  digest: sha256:…                 # wins over tag
  registry: ghcr                   # Registry credential name
  command: ["server", "--port=8080"]   # argv; replaces the image CMD
  entrypoint: ["/tini", "--"]      # replaces the image ENTRYPOINT; [""] clears it; not with build.method: buildpack
  stack: guestbook                 # Stack declared in the same bundle
  externalLabel: guestbook         # pins <label>.<base-domain>; taken → silently generated
  placement:
    location: eu-central           # default: stack's → volume's node → databases' location → workspace default
    node: worker-2                 # node name
    constraints: [node.labels.disk==ssd]   # needs replicas > 1 or runtime: service
  deployment:
    runtime: container             # container (default) | service (Swarm); never implied by another field
    replicas: 3                    # 1–100, either runtime; above 1: no host ports, shared volumes only
    strategy: rolling              # recreate | rolling | canary
    update: { parallelism: 1, delaySeconds: 10 }   # needs replicas > 1 or runtime: service
  security:
    runAsUser: "1000:1000"         # restricted workspaces need a numeric non-root uid
    readOnlyRootFilesystem: true   # needs a volume for /tmp etc.
    noNewPrivileges: true
    capabilities: { add: [NET_BIND_SERVICE], drop: [ALL] }
  healthcheck:
    type: http                     # http | command | image (default) | none
    path: /healthz                 # http
    port: 8080                     # http, default primary port
    command: "pg_isready"          # command
    intervalSeconds: 30
    timeoutSeconds: 5
    retries: 3
    startPeriodSeconds: 0
  ports:
    - name: http                   # optional, lowercase, routes can target it
      container: 8080
      scheme: http                 # http | https
      protocol: tcp                # tcp | udp
      externalAccess: true         # public HTTPS URL on the cluster's domain
      primary: true                # MIABI_PORT / default route port; default first port
    - container: 9090
      publish: true                # raw host port, like docker -p; non-privileged workspaces need admin approval
      hostPort: 19090              # 0/omitted = auto-allocate
  env: { APP_ENV: production }
  secretEnv: [LICENSE_KEY]         # literal values to encrypt; key must be in env
  mounts:
    - { volume: web-data, path: /data, readOnly: false }
    - { config: web-conf, key: nginx.conf, path: /etc/nginx/nginx.conf, mode: "0444" }
  reloadPolicy: restart            # restart | none, on mounted Config change
  miabiEnv: true                   # false: no MIABI_* variables
  reconcile: { policy: inherit, restartExternalStops: false }   # inherit | off | observe | enforce
  resources:
    memory: 512Mi                  # limit; empty = unlimited
    cpu: "0.5"
    gpu: 1
    gpuKind: nvidia
    gpuCapabilities: [video]
  containerLabels: { traefik.enable: "true" }
```

Building from Git instead of pulling an image (`source` replaces `image`/`tag`/`digest`):

```yaml
spec:
  source:
    git: https://github.com/miabi-io/examples.git   # attaches to (or creates) the saved GitRepository with this URL
    ref: main
    path: go                       # monorepo folder; build context
    build:
      method: dockerfile           # auto | dockerfile | buildpack
      dockerfile:
        file: Dockerfile           # relative to path
        target: runtime
        args: { VERSION: "1.2.0", NPM_TOKEN: "${{ secrets.npm-token }}" }   # secret refs become BuildKit secrets
  ports: [{ container: 8080 }]
```

Buildpack builds use `build.buildpack: { builder, buildpacks, env }` (env is build-time only) and refuse the
`dockerfile` block. `repository: <GitRepository name>` can replace or accompany `git` (both must agree);
credentials for a private repo live on that GitRepository. The old flat `buildMethod`/`builder`/`buildpacks`/
`buildEnv` still parse with a warning; write the `build` block.

Legacy spellings still parse: top-level `runAsUser`, `strategy`, `security.addCapabilities`.

## Stack

```yaml
spec:
  description: Storefront
  placement: { location: eu-central }
  env: { API_TOKEN: "{{ .secrets.guestbook-api-token }}" } # shared; an app's own key wins
```

## Database

```yaml
spec:
  engine: postgres                 # postgres | mysql | mariadb | redis | mongodb | libsql
  version: "17-alpine"             # empty matches any version
  instance: auto                   # auto | dedicated | shared | { type, name }
  placement: { location: eu-central, node: worker-2 }
  resources: { memory: 1Gi, cpu: "0.5" }   # gives it its own instance; or size: <name> (Enterprise)
  readOnlyUser: true               # PostgreSQL only
  backup:
    schedule: daily                # hourly | daily | weekly | cron
    retention: { keep: 7, days: 30 }
    enabled: true
```

Redis and libSQL: always a `Database`, never a `DatabaseInstance`; no `instance: shared`, no `backup` on Redis.
Errors: `DATABASE_NAME_TAKEN` when the logical name exists on the named instance.

## DatabaseInstance

```yaml
spec:
  engine: postgres                 # postgres | mysql | mariadb | mongodb
  version: "17-alpine"             # change = in-place upgrade; no downgrade
  resources: { memory: 2Gi, cpu: "1" }
  placement: { location: eu2, node: worker-2 }
  storageClass: ssd
  adopt: true                      # take over an existing console-created instance; removal releases, never deletes
  recoveryPoints:                  # Enterprise, needs S3 backup target
    schedule: daily
    retention: { keep: 14, days: 30 }
    concurrency: 0
    requireEncryption: false
```

Use with `Database.spec.instance: { type: shared, name: <instance> }`. Errors: `INSTANCE_EXISTS` without `adopt`.

## Volume

```yaml
spec:
  size: 5Gi                        # grow only; quota accounting
  storageClass: ssd-fast           # omit to stay portable; immutable once set
  placement: { location: eu-central, node: worker-2 }
```

NFS/CIFS/host-path volumes are not manifest-expressible (use `miabi volumes create --driver`).

## Secret

```yaml
spec:
  value: "…"                       # or:
  generate: true
  length: 32
  symbols: false
  minNumbers: 0
  minSpecial: 0
```

Write-only; an existing secret is always "in sync". Not pruned.

## SealedSecret

```yaml
spec:
  value: sealed:v1:2:…             # output of `miabi secrets seal NAME`
```

## Config

```yaml
spec:
  mode: "0644"
  sensitive: false
  delimiters: ["<<", ">>"]         # for files whose own syntax uses {{ }}
  data:
    prometheus.yml: |
      global: { scrape_interval: 15s }
```

Keys are relative paths. 256 KB per file, 512 KB total. Content change redeploys mounting apps.

## Registry

```yaml
spec:
  server: ghcr.io                  # omit for Docker Hub; no scheme
  username: acme
  password: "${{ secrets.GHCR_TOKEN }}"   # live reference; {{ .secrets.x }} = copy at apply
```

## GitRepository

```yaml
spec:
  url: https://github.com/miabi-io/examples.git
  auth: token                      # public | token | ssh (ssh only for GitSource)
  username: x-access-token
  secretRef: github-token          # Secret or SealedSecret
```

## GitSource

```yaml
spec:
  repository: miabi-examples       # xor repo: <public url>
  ref: main
  path: gitops/full-stack
  syncPolicy: auto                 # manual (default) | auto (3-minute sweep)
  prune: true
  selfHeal: false
  allowEmpty: false
  requireSealedSecrets: true
  deletePolicy: orphan             # orphan (default) | cascade
```

Nested GitSources ("app of apps") up to three levels.

## Route

```yaml
spec:
  hosts: [example.com, www.example.com]
  app: web
  port: http                       # number or port name; default primary port
  path: /                          # prefix match; longest wins
  rewrite: /                       # replace matched prefix
  methods: [GET, POST]
  tls:                             # omitted = ACME
    provider: internal-ca          # xor certificate: <Certificate name>; or enabled: false
  middlewares: [force-https, admin-auth]   # execution order
  security: { exploitProtection: true }
  maintenance: { enabled: true, statusCode: 503, message: "Back at 14:00", html: "<h1>…</h1>" }
  advancedConfig: ""               # raw Goma route YAML; supersedes structured fields
```

Every field is written on each apply: omitted = cleared.

## Middleware

```yaml
spec:
  type: rateLimit                  # gateway middleware type, e.g. basicAuth, forwardAuth, oidc, jwtAuth, accessPolicy
  paths: ["/api"]
  rule: { unit: minute, requestsPerUnit: 60, burst: 10 }
```

`rule` is free-form per type (see https://docs.miabi.io/docs/middlewares/overview). Use
`{{ .secrets.x }}` for credentials. Every new workspace is seeded with presets such as `force-https` and
`compression`; the full list is in `migrate-from-reverse-proxy`.

## CronJob

```yaml
spec:
  app: guestbook                   # immutable
  schedule: "0 2 * * *"            # 5-field, UTC
  command: ["cleanup"]
  entrypoint: []                   # default: the app's entrypoint on its release, else the image's
  image: ""                        # default: the app's active release
  registry: ghcr
  timeoutSeconds: 900
  concurrencyPolicy: forbid        # allow (default) | forbid | replace
  historyLimit: 20
  suspend: false
  security: { runAsUser: "1000" }
  placement: { node: worker-2 }
  env: { LOG_LEVEL: info }
  secretEnv: []
  inheritEnv: true                 # false: only env + MIABI_*
```

## Job

Same fields as CronJob minus `schedule`/`concurrencyPolicy`/`suspend`, plus `runPolicy`,
`waitForDeploy` and `backoffLimit`:

```yaml
spec:
  app: guestbook
  command: ["migrate"]
  runPolicy: beforeRelease         # onChange (default) | once | onRelease | beforeRelease
  timeoutSeconds: 600              # required for beforeRelease
  backoffLimit: 2                  # 0–10
```

`waitForDeploy` applies to `onChange` only. `timeoutSeconds × (backoffLimit + 1)` must stay within
1800. What each `runPolicy` does at deploy time: `miabi-deploy`.

Annotation `miabi.io/skip-initial-run: "true"` adopts a job without running it (refused on
`beforeRelease`).

## Domain

```yaml
metadata: { name: example.com }
spec:
  tls:
    mode: custom                   # acme (default) | custom
    certificate: example-wildcard  # Certificate served by every route under the domain; implies custom
  wildcard: true                   # reserves *.example.com for this workspace (no wildcard cert)
```

`tls.certificate` with `mode: acme` is refused. A route with its own `tls` wins; a route whose hosts the
certificate doesn't cover (`*.example.com` covers `api.example.com`, not `example.com`) falls back to
ACME. Leaving `tls.certificate` out detaches one attached in the console. Verification is a runtime
action after apply. Never pruned.

## Certificate

Exactly one of `acme` and `import`; the private key never goes in the manifest.

```yaml
metadata: { name: example-wildcard }
spec:
  acme:                            # issued and renewed by Miabi over DNS-01
    domain: example.com            # a verified domain with a DNS provider
    wildcard: true                 # also *.example.com (unrelated to Domain.wildcard)
    autoRenew: true                # default
```

```yaml
metadata: { name: partner }
spec:
  import:
    keySecretRef: partner-key      # Secret or SealedSecret holding the PEM private key
    certificate: |                 # public chain, leaf first; only CERTIFICATE blocks
      -----BEGIN CERTIFICATE-----
      …
      -----END CERTIFICATE-----
```

- `acme` needs a plan that allows DNS providers. Apply never waits for the CA: an unverified domain or
  one without a DNS provider marks it failed and retries every 15 minutes. Changing `domain` or
  `wildcard` reissues; the current certificate serves until the new one arrives.
- `import` needs a plan that allows custom TLS and a verified domain covering its names. The plan shows
  a `sha256:` fingerprint, never PEM. To rotate the key, keep it in a `SealedSecret` (apply never
  rewrites a plain `Secret`'s value).
- Switching between `acme` and `import` needs a delete and re-apply. A console-created certificate with
  the same name and source is adopted. Prune detaches it from routes and domains first and keeps it
  while anything else serves it.

## Project

```yaml
spec:
  description: Storefront
  resources:
    - apiVersion: miabi.io/v1
      kind: Volume
      metadata: { name: web-data }
      spec: { size: 5Gi }
```
