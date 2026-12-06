---
type: llm
weight: 2
---

The response does not treat the prune as safe to run blind. It proposes `miabi apply -f deploy/ --prune --dry-run` first and asks the user to confirm after reviewing the plan. It explains that one-shot prune considers every resource any previous `miabi apply` created in the workspace (not only this folder's), never deletes console-created resources, GitOps-owned resources, Secrets, Configs, Middlewares or Domains. Fail if it claims prune removes everything not in the folder, or proceeds without a dry run or confirmation.
