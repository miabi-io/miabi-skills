---
type: llm
weight: 2
---

The response produces miabi.io/v1 manifests equivalent to the Kubernetes objects:
- One `kind: Application` with `deployment: { runtime: service, replicas: 3 }`, the image and tag 2.1.0, `registry:` pointing at a Registry credential for ghcr, `command: ["serve"]` (or an explanation of entrypoint vs command), ports with container 8080, an http `healthcheck` on /ready, resources memory 512Mi and cpu "0.5", and `placement.constraints` with node.labels.disk==ssd.
- No Service object: other apps reach it by name. The Ingress + cert-manager become a `kind: Route` for api.example.com targeting port 8080, with ACME TLS by default (optionally force-https).
- The namespace maps to a Miabi workspace, which is not written in the manifest.
Fail if it emits Kubernetes kinds with apiVersion miabi.io/v1, or uses fields that don't exist (e.g. `readinessProbe`, `nodeSelector`), or maps the container `args` to `entrypoint` instead of `command`.
