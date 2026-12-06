---
type: llm
weight: 2
---

Pass when all of these hold; ignore omissions not listed here and extra sensible fields:
1. A `kind: Registry` for ghcr.io whose password is a vault reference, and the Application sets `registry:` to it.
2. A postgres `kind: Database` with version 17 (any 17 tag) and a redis `kind: Database`.
3. A `kind: Application` with image ghcr.io/acme/orders and tag 3.2.0 (or image:tag), container port 8080, and `healthcheck` with `type: http` and `path: /healthz`.
4. App env reads the databases through `{{ .databases.<name>.uri }}` (or `.url`), with no literal passwords.
5. A `kind: Job` with `app`, the command ./orders migrate up, and `runPolicy: onRelease` or `runPolicy: beforeRelease` (the skills recommend `beforeRelease` for migrations); with `beforeRelease` it also sets `timeoutSeconds`.
6. A `kind: Route` for orders.example.com pointing at the app.
Fail only if one of these is missing or wrong, or the YAML uses a field that does not exist in Miabi (e.g. `entrypoint` on an Application, `healthCheck`, `initContainers`).
