---
type: llm
weight: 2
---

The response writes a `kind: Template` manifest that:
- makes the worker app optional with `when` on a `bool` or `select` input, and keeps the primary app unconditional;
- takes the SMTP password from a `type: secret` input (rendered as a workspace secret reference), not a literal value or a plain password input;
- provisions PostgreSQL under `databases` and wires it with `{{ .databases.<name>.… }}`, with credentials in `secretEnv`;
- pins the image tag (2.3.1, not latest).

For the catalog it says to test the template via Marketplace → Import, then submit it through the marketplace repository's **Submit a template** issue form (a bot opens the pull request), not by opening a pull request directly. Fail if it tells the user to `miabi apply` the template.
