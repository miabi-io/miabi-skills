---
name: troubleshoot-worker-healthcheck
tags:
- troubleshooting
max_turns: 15
timeout_seconds: 300
allowed_tools:
- Read
- Glob
- Grep
- Skill
---

Our queue worker on Miabi uses the same image as our web app (the image has a HEALTHCHECK hitting :8080/health). As a Swarm service the worker's task keeps getting replaced every minute or so. Logs look normal. Why?
