---
type: llm
weight: 2
---

Pass when all of these hold; ignore anything else, including the order of compression and auth:
1. One `kind: Route` with hosts guestbook.example.com and www.guestbook.example.com and port 8080; no Traefik labels are kept for routing.
2. Its `middlewares` list starts with `force-https` and includes `compression`.
3. A `kind: Middleware` of `type: basicAuth` replaces admin-auth, with the password hash referenced from the vault (`{{ .secrets.<name> }}`), not written inline.
4. It tells the user to un-double the `$$` from the Compose label when storing the hash.
