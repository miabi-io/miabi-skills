---
name: db-version-change
tags:
- databases
max_turns: 15
timeout_seconds: 300
allowed_tools:
- Read
- Glob
- Grep
- Skill
---

In our Miabi manifest the Database `shop-db` has `version: "16-alpine"`. Can I just change it to "17-alpine" and re-apply to upgrade Postgres?
