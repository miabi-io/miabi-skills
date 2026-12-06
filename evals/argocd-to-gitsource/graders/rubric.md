---
type: llm
weight: 2
---

The response maps the Argo CD Application to a Miabi `kind: GitSource` with `syncPolicy: auto`, `prune: true`, `selfHeal: true` and `path: clusters/prod`, using a `kind: GitRepository` (auth token, secretRef to a Secret or SealedSecret) for the private repo. It explains that app-of-apps is done with nested GitSources committed to the watched repository (up to three levels). It does not put a plaintext token in the YAML.
