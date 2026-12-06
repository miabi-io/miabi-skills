---
name: github-actions-deploy
tags:
- cicd
max_turns: 15
timeout_seconds: 300
allowed_tools:
- Read
- Glob
- Grep
- Skill
---

Set up GitHub Actions so every push to main deploys the new image tag of our `web` app on Miabi, and fails the workflow if the rollout fails.
