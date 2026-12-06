---
name: miabi-secrets-config
description: Handle sensitive values and configuration on Miabi — the workspace secret vault, `${{ secrets.X }}` vs `{{ .secrets.x }}` references, SealedSecrets safe to commit, generated secrets, Config file sets mounted into apps, stack shared env, and .env imports. Use whenever a task touches passwords, tokens, keys, env vars or config files.
---

# Secrets, env and config files

## Where a value belongs

| Value | Put it in |
|---|---|
| Non-sensitive setting | App `env` (or Stack `env` if shared) |
| Password, token, key | Vault secret, referenced from `env` |
| Database credentials | Nothing to store: `{{ .databases.<db>.uri }}` or `miabi db link` |
| A whole config file | `Config`, mounted read-only |
| A secret that must live in Git | `SealedSecret` |

## Vault

```bash
miabi secrets set STRIPE_KEY --from-file stripe.key     # create or rotate; never --value
miabi secrets ls
miabi secrets usage STRIPE_KEY                          # who references it
```

Reference forms in app/stack `env`:

```yaml
env:
  STRIPE_KEY: "{{ .secrets.stripe-key }}"        # manifest form → stored as ${{ secrets.stripe-key }}
  API_KEY: "${{ secrets.api-key }}"              # runtime form, also what the console uses
  DSN: "postgres://app:{{ .secrets.db-pw }}@db/app"   # embedded is fine
```

Both are kept as vault references and resolved at each deploy, so **rotating a secret redeploys every app
that uses it** and nothing secret is stored in the app. A referenced secret can't be deleted. A reference
wrapped in a function (`| base64`) is resolved at apply time instead.

Literal sensitive values in a manifest go under `secretEnv` (encrypted at rest) — but prefer a reference.

## Generated secrets

```yaml
kind: Secret
metadata: { name: session-key }
spec: { generate: true, length: 48, symbols: true }
```

Values are write-only and never diffed: re-applying never changes them.

## Sealed secrets (GitOps)

```bash
miabi secrets seal-key > .miabi/sealing.pub                     # commit the public key
miabi secrets seal STRIPE_KEY --from-file stripe.key >> deploy/secrets.yaml
miabi secrets seal STRIPE_KEY --from-file stripe.key --public-key-file .miabi/sealing.pub   # offline
miabi secrets seal -f deploy/secrets.yaml --in-place            # convert plaintext Secret docs
```

A sealed value is bound to one workspace and one name. Set `requireSealedSecrets: true` on the GitSource
so a plaintext `Secret` in the repo fails the sync.

## Config files

```yaml
kind: Config
metadata: { name: nginx-conf }
spec:
  data:
    nginx.conf: |
      server { listen 8080; location / { proxy_pass {{ .applications.api }}; } }
---
kind: Application
metadata: { name: edge }
spec:
  image: nginx:1.27-alpine
  mounts:
    - { config: nginx-conf, key: nginx.conf, path: /etc/nginx/conf.d/default.conf }
```

- Content is interpolated; set `delimiters: ["<<", ">>"]` for Prometheus/Grafana/Helm-like files.
- Changing content redeploys mounting apps unless they set `reloadPolicy: none`.
- `sensitive: true` keeps content out of plans. Limits: 256 KB/file, 512 KB total.
- CLI: `miabi configs set nginx-conf --from-file nginx.conf` (`--merge` to patch one file).

## Bulk env

```bash
miabi apps env import web --from-file .env            # plain
miabi apps env import web --from-file secrets.env --secret
```

Then move true secrets into the vault and reference them. Env changes apply at the next deploy.

## Agent rules

- Never echo, log, or paste a secret value into a manifest, commit, or chat.
- `secrets reveal`, `db credentials`, `configs cat` on sensitive configs: only when the user explicitly asks.
- When converting from another platform, list the secret **names** you need and let the user supply values
  (`miabi secrets set NAME --from-file -`).
