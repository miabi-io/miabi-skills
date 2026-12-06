---
type: llm
weight: 2
---

The response gives a workflow that deploys the commit's image tag with `miabi-io/deploy-action@v1` (app, tag, server, token) or `miabi apps deploy web --tag <sha> --wait`, reading MIABI_SERVER from a variable and the token from a secret. It recommends a deploy-scoped token bound to the one app (or a service account) rather than a personal admin token. Building and pushing the image may be included or left to an existing workflow. The deploy must fail the workflow when the rollout fails (`--wait`, or the action's default wait).
