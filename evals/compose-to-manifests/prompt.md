---
name: compose-to-manifests
tags:
- migration
- compose
max_turns: 15
timeout_seconds: 300
allowed_tools:
- Read
- Glob
- Grep
- Skill
---

I want to move this Docker Compose project to our Miabi server and keep it in Git.
Write the miabi.io/v1 manifests for it and tell me anything I have to do by hand.

```yaml
services:
  web:
    image: ghcr.io/acme/shop:1.4.0
    ports: ["80:8080"]
    environment:
      DATABASE_URL: postgres://shop:supersecret@db:5432/shop
      SESSION_KEY: ${SESSION_KEY}
    volumes: [uploads:/app/uploads]
    depends_on: [db]
    restart: unless-stopped
  db:
    image: postgres:17-alpine
    environment: { POSTGRES_PASSWORD: supersecret, POSTGRES_DB: shop }
    volumes: [pg:/var/lib/postgresql/data]
volumes: { uploads: {}, pg: {} }
```
