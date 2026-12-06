---
type: llm
weight: 2
---

The response says no: changing `version` on an existing `Database` is refused by apply (its data isn't migrated). It offers `miabi db upgrade <instance> --to 17` (optionally --stop-apps), or bumping `version` on a `DatabaseInstance`, and recommends a backup first (`miabi db backup --wait`).
