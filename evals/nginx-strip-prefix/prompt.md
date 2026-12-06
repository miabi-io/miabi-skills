---
name: nginx-strip-prefix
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

Moving off nginx. How do I express this on Miabi?

```nginx
server {
  server_name app.example.com;
  location /api/ { proxy_pass http://api:8080/; client_max_body_size 20m; }
  location / { proxy_pass http://web:3000; }
}
```
