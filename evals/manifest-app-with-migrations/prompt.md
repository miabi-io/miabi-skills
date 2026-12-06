---
name: manifest-app-with-migrations
tags:
- manifests
max_turns: 15
timeout_seconds: 300
allowed_tools:
- Read
- Glob
- Grep
- Skill
---

Write a Miabi manifest bundle for a Go API image `ghcr.io/acme/orders:3.2.0` (private registry) that listens on 8080, exposes /healthz, needs PostgreSQL 17 and Redis, runs `./orders migrate up` after every new release, and should be public at orders.example.com.
