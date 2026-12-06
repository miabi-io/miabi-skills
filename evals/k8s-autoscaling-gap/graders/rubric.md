---
type: llm
weight: 2
---

The response states plainly that Miabi has no equivalent of HorizontalPodAutoscaler or PodDisruptionBudget, and suggests what is available instead (a fixed `deployment.replicas` on a Swarm service, rolling updates with `update.parallelism`, health-gated rollouts). Fail if it invents an autoscaling or disruption-budget manifest field or CLI command, or implies one exists.
