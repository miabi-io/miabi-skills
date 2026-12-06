---
type: llm
weight: 2
---

The response says the most likely cause is that shop.example.com is not under a verified Domain in the workspace (Networking → Domains), and that the route's offline reason is shown in Networking → Routes. It also covers DNS pointing at the gateway / ACME issuance and testing with `curl --resolve`. Fail if it tells the user to redeploy the app as the main fix.
