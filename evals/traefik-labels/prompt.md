---
name: traefik-labels
tags:
- migration
- proxy
max_turns: 15
timeout_seconds: 300
allowed_tools:
- Read
- Glob
- Grep
- Skill
---

These are the Traefik labels on my guestbook service. What's the Miabi equivalent?

```yaml
labels:
  - traefik.enable=true
  - traefik.http.routers.gb.rule=Host(`guestbook.example.com`) || Host(`www.guestbook.example.com`)
  - traefik.http.routers.gb.tls.certresolver=letsencrypt
  - traefik.http.routers.gb.middlewares=to-https,gzip,admin-auth
  - traefik.http.services.gb.loadbalancer.server.port=8080
  - traefik.http.middlewares.to-https.redirectscheme.scheme=https
  - traefik.http.middlewares.gzip.compress=true
  - traefik.http.middlewares.admin-auth.basicauth.users=ops:$$apr1$$H6uskkkW$$IgXLP6ewTrSuBkTrqE8wj/
```
