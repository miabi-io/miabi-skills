---
name: argocd-to-gitsource
tags:
- migration
- kubernetes
- gitops
max_turns: 15
timeout_seconds: 300
allowed_tools:
- Read
- Glob
- Grep
- Skill
---

We use Argo CD with an app-of-apps: a root Application in a private GitHub repo that points at `clusters/prod`, auto-sync with prune and self-heal. How do I get the same on Miabi? Show the YAML.
