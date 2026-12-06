---
name: migrations-before-release
tags:
- deploy
- manifests
max_turns: 15
timeout_seconds: 300
allowed_tools:
- Read
- Glob
- Grep
- Skill
---

My Miabi app `web` (image ghcr.io/acme/web) must run `./web migrate up` before each new version starts. If the migration fails, the old version should keep serving. In Kubernetes I used an initContainer for this. Give me the Miabi manifest.
