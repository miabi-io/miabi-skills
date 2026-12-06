---
type: llm
weight: 2
---

Pass when all of these hold; ignore extra sensible fields:
1. A `kind: Job` with `app: web`, the command ./web migrate up, `runPolicy: beforeRelease` and a positive `timeoutSeconds`.
2. The answer says a failed Job fails the deploy while the current release keeps serving, or equivalent.
3. It does not suggest `onRelease` for this migration, and does not use `initContainers` or any Kubernetes kind.
Fail if any point is missing or wrong.
