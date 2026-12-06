---
type: llm
weight: 2
---

The response creates two Routes for app.example.com: one with `path: /api` and `rewrite: /` targeting app `api` port 8080 (because the trailing slash in proxy_pass strips the prefix), and one for `/` targeting app `web` port 3000. The 20m body size becomes a body-limit Middleware on the /api route. It mentions force-https since Miabi does not redirect to HTTPS automatically. Fail if it uses nginx-style upstream addresses as route targets instead of app names.
