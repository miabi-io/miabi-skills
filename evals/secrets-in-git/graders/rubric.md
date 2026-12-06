---
type: llm
weight: 2
---

The response recommends a SealedSecret created with `miabi secrets seal` (or a vault secret created out of band) referenced from env as `{{ .secrets.<name> }}` or `${{ secrets.NAME }}`, and suggests `requireSealedSecrets: true` on the GitSource. It notes the sealed value is bound to one workspace. It passes values via --from-file or stdin rather than --value. Fail if it suggests committing the plaintext key or a plain `kind: Secret` with `value:`.
