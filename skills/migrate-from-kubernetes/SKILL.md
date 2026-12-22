---
name: migrate-from-kubernetes
description: Map Kubernetes, Helm, Kustomize and Argo CD concepts to Miabi and convert workloads — Deployment, StatefulSet, Service, Ingress, ConfigMap, Secret, PVC, CronJob, Job, probes, resources, affinity, RBAC — with what has no equivalent. Use when a user compares Miabi to Kubernetes or migrates manifests, charts or clusters.
---

# Migrating from Kubernetes

Miabi runs on Docker and Docker Swarm, not Kubernetes. It keeps the parts teams use daily (declarative
manifests, GitOps, rolling/canary deploys, health-gated rollouts, managed databases, routing with TLS) and
drops the cluster machinery. Expect fewer objects: Services, Ingress controllers, cert-manager and operators
mostly disappear into Application, Route and Database.

## Resource comparison

| Kubernetes | Miabi | Notes |
|---|---|---|
| Cluster | Cluster, seen by workspaces as a **location** | Single node or Docker Swarm |
| Node pool / node labels | Node pools, `placement.constraints` | Pools only bind through Enterprise plan placement; services can match `node.labels.miabi.pool==<pool>` or any `node.labels.x==y` |
| Namespace | **Workspace** | Hard tenant boundary; also the RBAC scope |
| Deployment | `Application` | `deployment.runtime: service` + `replicas` for >1 replica |
| ReplicaSet / Pod | Release / container or Swarm task | Not managed directly |
| Pod with sidecars | Several `Application`s in one `Stack` | No shared localhost; talk by app name |
| initContainer (migrations, seeds) | `Job` with `runPolicy: beforeRelease` + `timeoutSeconds` | Runs once per deploy in the new image before it starts; a failure fails the deploy. Not per replica or restart |
| initContainer (wait-for, chown) | Image entrypoint | No per-container init step; volumes are chowned for `runAsUser` |
| StatefulSet (app) | `Application` + `Volume`, 1 replica | Node-local volume pins the node |
| StatefulSet (Postgres/MySQL/Redis/Mongo) | `Database` / `DatabaseInstance` | Managed credentials, backups, upgrades |
| DaemonSet | No equivalent | |
| Service (ClusterIP) | Nothing to declare | `http://<app>:<port>`, `{{ .applications.<app> }}` |
| Service DNS `svc.ns.svc.cluster.local` | App name | Same location; Swarm for cross-node |
| Service (NodePort / LoadBalancer) | `ports: [{ publish: true, hostPort }]` | Admin approval outside privileged workspaces |
| Ingress / Gateway API HTTPRoute | `Route` | hosts + path prefix + methods → app:port |
| Ingress annotations (auth, rate limit, redirects) | `Middleware`, listed on the route in order | Seeded: `force-https`, `hsts`, `rate-limit`, … |
| cert-manager Issuer / Certificate | Route `tls` (ACME default); `Certificate` with `acme` (DNS-01, `wildcard: true`) | Imported certs: `Certificate` with `import` + `keySecretRef`; serve via Route or Domain `tls.certificate` |
| ConfigMap (env) | `env` / Stack `env` | |
| ConfigMap (files) | `Config` + `mounts: [{ config, key, path }]` | Content change redeploys |
| Secret | `Secret` + `{{ .secrets.x }}` | Resolved at deploy; rotation redeploys |
| Bitnami SealedSecret | `SealedSecret` (`miabi secrets seal`) | Sealed per workspace + name |
| External Secrets Operator | No equivalent | Rotate via `miabi secrets set` from your pipeline |
| PersistentVolumeClaim | `Volume` | `size` grow-only |
| StorageClass | Storage class (`storageClass`) | Operator-defined; immutable once set |
| ReadWriteMany (NFS) | `miabi volumes create --driver nfs` | Not manifest-expressible |
| CronJob | `CronJob` | Runs in an app's image/env/volumes; `concurrencyPolicy` allow/forbid/replace |
| Job | `Job` | `runPolicy` onChange / once / onRelease / beforeRelease, `backoffLimit` |
| container `command` / `args` | `entrypoint` / `command` | Names swap: Miabi `command` is the image CMD |
| `resources.limits` | `resources: { memory, cpu }` | Limits only; no requests |
| `resources.requests` | No equivalent | |
| GPU (`nvidia.com/gpu`) | `resources.gpu`, `gpuKind`, `gpuCapabilities` | |
| readiness/liveness probe | `healthcheck` (`http` / `command`) | One check; gates rollouts |
| startupProbe | `healthcheck.startPeriodSeconds` | |
| RollingUpdate `maxSurge`/`maxUnavailable` | `deployment.strategy: rolling`, `update.parallelism`, `delaySeconds` | |
| Argo Rollouts / Flagger canary | `deployment.strategy: canary` | Weights tuned in the console |
| HorizontalPodAutoscaler | No equivalent | Set `replicas` |
| nodeSelector / nodeAffinity | `placement.constraints`, `placement.node` | Services only for constraints |
| Taints / tolerations, PodDisruptionBudget, PriorityClass | No equivalent | |
| securityContext | `security.runAsUser`, `readOnlyRootFilesystem`, `noNewPrivileges`, `capabilities` | Workspace security profile on top |
| imagePullSecrets | `Registry` + `spec.registry` | |
| Downward API (pod name, node) | `MIABI_*` vars (`MIABI_NODE`, `MIABI_REPLICA`, …) | |
| NetworkPolicy | Workspace network isolation | No per-app policy |
| Role / RoleBinding | Workspace roles | Viewer, Developer, Admin, Owner |
| ServiceAccount (for CI) | Service accounts / scoped API tokens | |
| CRDs / operators | No equivalent | |
| Helm chart | `Project` bundle, or a marketplace `Template` with `inputs` | No values templating in plain manifests |
| Kustomize overlays | One directory per environment/workspace | Generate per-env files in CI if needed |
| Argo CD Application | `GitSource` | `syncPolicy: auto`, `prune`, `selfHeal`; app-of-apps = nested GitSources |
| `kubectl apply` / `diff` / `delete -f` | `miabi apply -f` / `--dry-run` / `miabi delete -f` | |
| `kubectl rollout status` / `undo` | `miabi apps deploy --wait` / `miabi apps rollback` | |
| `kubectl logs` | `miabi apps logs [--follow]` | |
| `kubectl config use-context` | `miabi context use` | |

When unsure whether something exists, say so and check the docs rather than inventing a field.

## Converting a Deployment

```yaml
# Kubernetes (abridged)
kind: Deployment
metadata: { name: api, namespace: guestbook }
spec:
  replicas: 3
  template:
    spec:
      imagePullSecrets: [{ name: ghcr }]
      containers:
        - name: api
          image: ghcr.io/miabi-io/guestbook:3.4.0
          args: ["server"]
          ports: [{ containerPort: 8080 }]
          env:
            - { name: DB_URL, valueFrom: { secretKeyRef: { name: api-db, key: url } } }
            - { name: LOG_LEVEL, valueFrom: { configMapKeyRef: { name: api, key: level } } }
          readinessProbe: { httpGet: { path: /healthz, port: 8080 }, periodSeconds: 10 }
          resources: { limits: { memory: 512Mi, cpu: 500m } }
      nodeSelector: { disk: ssd }
```

```yaml
# Miabi — applied to the "guestbook" workspace
apiVersion: miabi.io/v1
kind: Application
metadata: { name: api }
spec:
  image: ghcr.io/miabi-io/guestbook
  tag: "3.4.0"
  registry: ghcr
  command: ["server"]
  deployment: { runtime: service, replicas: 3, strategy: rolling }
  placement: { constraints: [node.labels.disk==ssd] }
  ports: [{ name: http, container: 8080 }]
  healthcheck: { type: http, path: /healthz, intervalSeconds: 10 }
  resources: { memory: 512Mi, cpu: "0.5" }
  env:
    DB_URL: "{{ .databases.api-db.uri }}"
    LOG_LEVEL: info
```

Translation details:

- `args` → `command`, and K8s `command` → `entrypoint`: Miabi uses the Compose meaning, so the names
  swap. Omitted, each falls back to the image's; `entrypoint: [""]` clears the image's ENTRYPOINT.
- CPU millicores → cores: `500m` → `"0.5"`. Memory units carry over (`Mi`, `Gi`).
- `secretKeyRef` to a DB URL → a `Database` and `{{ .databases.<db>.uri }}`; other secrets → vault references.
- `Service` + `Ingress` for `api` → a `Route` (custom host) or `externalAccess: true`.
- Multi-container pods: split into apps; replace `localhost:<port>` with `<app>:<port>`.

## Migration workflow

1. **Inventory** per namespace:
   `kubectl get deploy,sts,ds,svc,ing,cm,secret,pvc,cronjob,job,hpa -n <ns> -o yaml > inventory.yaml`
   (Helm: `helm template` or `helm get manifest`). Do not paste Secret data into chat; list names only.
2. **Map** each object with the table; flag everything with "No equivalent" to the user up front.
3. **Write** one directory of manifests per namespace/workspace; databases become `Database`.
4. **Secrets**: the user recreates values in the vault (`miabi secrets set … --from-file -`) or seals them.
5. **Dry run**: `miabi apply -f deploy/<ns> --dry-run`; fix every unresolvable reference.
6. **Data**: dump/restore databases; copy PVC contents to volumes (`kubectl cp` out, `miabi volumes cp` in).
7. **Apply + verify** on external-access URLs, then add `Domain` + `Route`s and switch DNS.
8. **Hand to GitOps**: a `GitSource` per workspace replacing the Argo CD Application.
