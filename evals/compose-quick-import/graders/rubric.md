---
type: llm
weight: 2
---

The response recommends `miabi stacks import` (optionally with --deploy/--wait) and warns about the parts that will not come across:
- The `build: .` service is skipped by the import: the user must push an image (or deploy that service from Git / a pipeline) first.
- The bind mount `./config:/etc/app` is skipped: suggest a Miabi Config (or baking the file into the image).
- Environment values are imported as plain variables; secrets should be moved into the vault.
It may mention Docker Import for containers already running on a managed node. Fail if it claims the import builds images or keeps bind mounts.
