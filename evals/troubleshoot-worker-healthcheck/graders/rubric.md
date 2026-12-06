---
type: llm
weight: 2
---

The response identifies that the image's baked-in HTTP HEALTHCHECK fails in the worker (nothing listens on 8080), so Swarm marks the task unhealthy and replaces it, and fixes it with `healthcheck: { type: none }` (or a command check suited to the worker) on that app.
