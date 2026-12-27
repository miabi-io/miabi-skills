---
name: migrate-from-reverse-proxy
description: Convert Traefik labels, Caddyfiles and nginx server blocks into Miabi Routes and Middlewares — host/path rules, TLS and certificate resolvers, redirects, auth (basic, forward, OIDC, JWT), rate limits, IP/geo policies, headers, and a safe cutover. Use when a user's existing routing lives in Traefik, Caddy or nginx.
---

# Migrating from Traefik, Caddy and nginx

## Mental model

| Concept | Traefik | Caddy | nginx | Miabi |
|---|---|---|---|---|
| Which requests | router `rule` | site address + `handle` | `server_name` + `location` | Route `hosts` + `path` (+ `methods`) |
| Where they go | service port | `reverse_proxy app:3000` | `proxy_pass` | Route `app` + `port` |
| Certificates | `certresolver` | automatic | certbot | Route `tls`: ACME by default |
| Policies | middlewares | directives | directives | Route `middlewares`, in order |
| Shared policies | `@file` middlewares | snippets | `include` | Workspace `Middleware`, named on any route |

Rules that catch people:

- Point at an **application**, never an address or container name.
- **No automatic HTTP→HTTPS redirect**: list `force-https` first.
- Hosts must sit under a **verified Domain** before the route goes live (verify while the old proxy still serves).
- `path` is a **prefix**; the longest path wins (no priorities).
- A manifest route is fully described by its fields — omitted ones are cleared.

## Seeded middlewares (every new workspace)

`force-https`, `compression`, `redirect-to-www`, `redirect-to-apex`, `security-headers`, `hsts`,
`rate-limit` (100/min/client), `noindex`. Older workspaces may lack some; create from the preset.

## Chain order

1. Redirects (`force-https`, then www/apex)
2. Cheap filters (IP/country policy, UA block, rate limit)
3. Authentication (basic, forward, OIDC, JWT, LDAP)
4. Request/response shaping (headers, body limit, cache, compression)

## Traefik

```yaml
labels:
  - traefik.http.routers.app.rule=Host(`app.example.com`) || Host(`www.app.example.com`)
  - traefik.http.routers.app.tls.certresolver=letsencrypt
  - traefik.http.routers.app.middlewares=to-https,gzip
  - traefik.http.services.app.loadbalancer.server.port=8080
```

```yaml
apiVersion: miabi.io/v1
kind: Route
metadata: { name: app }
spec:
  hosts: [app.example.com, www.app.example.com]
  app: app
  port: 8080
  middlewares: [force-https, compression]
```

| Traefik | Miabi |
|---|---|
| ``Host(`a`) && PathPrefix(`/api`)`` | `hosts: [a]`, `path: /api` |
| `Method(...)` | `methods:` |
| `HostRegexp`, `Header`, `Query` matchers | None (canary can split by header/cookie/query between two releases) |
| `ClientIP` | IP access policy middleware |
| `stripprefix` | Route `rewrite: /` |
| `addprefix` / `replacepath(regex)` | Add prefix / Rewrite path (regex) middleware |
| `redirectscheme` | `force-https` |
| `redirectregex` www↔apex | `redirect-to-www` / `redirect-to-apex` |
| `compress` | `compression` |
| `basicauth` | Basic auth (htpasswd hashes work; un-double `$$` from Compose labels) |
| `forwardauth` (Authelia, oauth2-proxy) | Forward auth; or OIDC at the gateway |
| `ratelimit` | Rate limit |
| `ipallowlist` | IP access policy |
| `headers` (custom, CORS, HSTS) | Request/Response headers, `hsts`, `security-headers` |
| `buffering.maxRequestBodyBytes` | Body limit |
| `errors` | Error interceptor |
| weighted services / mirroring | Canary deployment |
| `certresolver` HTTP/TLS challenge | Nothing (ACME default) |
| `certresolver` DNS challenge, wildcard | DNS provider + `Certificate` with `acme: { domain, wildcard: true }`, served by Domain `tls.certificate` |
| file-provider certificate | `Certificate` with `import` (key in a SealedSecret), then `tls.certificate: <name>` |
| TCP/UDP routers | Published host port or port forwarding |

Basic auth carried over (store the hash in the vault):

```yaml
apiVersion: miabi.io/v1
kind: Middleware
metadata: { name: admin-auth }
spec:
  type: basicAuth
  rule:
    users:
      - username: ops
        password: "{{ .secrets.ops_htpasswd }}"
```

## Caddy

| Caddyfile | Miabi |
|---|---|
| `example.com { reverse_proxy app:3000 }` | Route hosts `example.com` → app port 3000, plus `force-https` |
| `handle_path /api/* { reverse_proxy api:8080 }` | Route `path: /api`, `rewrite: /`, app `api` |
| `handle /api/*` | Route `path: /api` (no rewrite) |
| `encode zstd gzip` | `compression` |
| `basicauth` | Basic auth middleware |
| `forward_auth` | Forward auth middleware |
| `header` | Response headers middleware |
| `redir https://www.{host}{uri}` | `redirect-to-www` |
| `tls internal` / custom CA | Named certManager provider, `tls.provider` |
| `file_server` / `root` | Package the files in an image, deploy it as an app |

## nginx

| nginx | Miabi |
|---|---|
| `server_name a.com b.com` | `hosts: [a.com, b.com]` |
| `location /api/ { proxy_pass http://api:8080/; }` (trailing slash strips) | `path: /api`, `rewrite: /`, app `api` |
| `location /api/ { proxy_pass http://api:8080; }` | `path: /api` |
| `limit_except GET POST` | `methods: [GET, POST]` |
| WebSocket `Upgrade`/`Connection` headers | Nothing; upgrades pass through |
| certbot `ssl_certificate` | ACME default; remove certbot |
| `return 301 https://$host$request_uri` | `force-https` |
| `auth_basic` + `auth_basic_user_file` | Basic auth middleware with the htpasswd hashes |
| `auth_request` | Forward auth |
| `limit_req` | Rate limit |
| `allow` / `deny` | IP access policy |
| `add_header` | Response headers |
| `proxy_set_header` | Request headers (Host, X-Forwarded-* are set by the gateway) |
| `client_max_body_size` | Body limit |
| `gzip on` | `compression` |
| `proxy_cache` | HTTP cache |
| `error_page` | Error interceptor |
| `upstream` with several servers | Replicas of one app (`deployment.replicas`) |
| `ssl_certificate` | `Certificate` with `import` (key in a SealedSecret), then `tls.certificate` |
| `root` / `try_files` static site | Build an nginx/static image and deploy it as an app |
| `stream {}` (TCP/UDP) | Published host port / port forwarding |

## No equivalent

Header/query/regex-host matching, proxying to something that isn't a Miabi app (run a small proxy app
instead), serving host files, TCP/UDP routing via routes. `advancedConfig` (raw Goma route YAML) is the
escape hatch for gateway features the manifest doesn't model.

## Cutover

1. Turn on `externalAccess` for each app's port and confirm the app works without your routes.
2. Register and verify domains; `miabi apply -f routes.yaml --dry-run`, then apply.
3. Stop the old proxy so the gateway takes 80/443; test each host:
   `curl -I --resolve example.com:443:<server-ip> https://example.com/`
4. Keep the old config until every host answers — restarting it is the rollback.
5. Watch **Networking → Routes** (each route live/offline with a reason) and Workspace Analytics.
