---
name: secrets-in-git
tags:
- secrets
- gitops
max_turns: 15
timeout_seconds: 300
allowed_tools:
- Read
- Glob
- Grep
- Skill
---

Our Miabi app needs a Stripe API key. We deploy from a Git repo with GitOps. How should we store the key so nothing sensitive is in the repo?
