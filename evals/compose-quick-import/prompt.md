---
name: compose-quick-import
tags:
- migration
- compose
- cli
max_turns: 15
timeout_seconds: 300
allowed_tools:
- Read
- Glob
- Grep
- Skill
---

What's the fastest way to get my existing docker-compose.yml project running on Miabi? It has a web service built with `build: .`, a redis, and a bind mount `./config:/etc/app`. I just want it up today; GitOps can come later.
