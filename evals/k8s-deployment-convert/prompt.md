---
name: k8s-deployment-convert
tags:
- migration
- kubernetes
max_turns: 15
timeout_seconds: 300
allowed_tools:
- Read
- Glob
- Grep
- Skill
---

Convert this Kubernetes setup to Miabi manifests. It runs in the `shop` namespace.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata: { name: api, namespace: shop }
spec:
  replicas: 3
  template:
    spec:
      imagePullSecrets: [{ name: ghcr }]
      containers:
        - name: api
          image: ghcr.io/acme/api:2.1.0
          args: ["serve"]
          ports: [{ containerPort: 8080 }]
          readinessProbe: { httpGet: { path: /ready, port: 8080 } }
          resources: { limits: { memory: 512Mi, cpu: 500m } }
      nodeSelector: { disk: ssd }
---
apiVersion: v1
kind: Service
metadata: { name: api, namespace: shop }
spec: { selector: { app: api }, ports: [{ port: 80, targetPort: 8080 }] }
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: api
  namespace: shop
  annotations: { cert-manager.io/cluster-issuer: letsencrypt }
spec:
  rules:
    - host: api.example.com
      http: { paths: [{ path: /, pathType: Prefix, backend: { service: { name: api, port: { number: 80 } } } }] }
```
