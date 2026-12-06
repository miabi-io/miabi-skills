---
type: llm
weight: 2
---

The response converts the Compose file into miabi.io/v1 manifests that a Miabi apply would accept:
- The postgres service becomes a managed `kind: Database` (engine postgres), not an Application running the postgres image.
- The web app reads its database URL through `{{ .databases.<name>.uri }}` (or `.url`) instead of a hardcoded password.
- SESSION_KEY becomes a vault secret reference (`{{ .secrets.<name> }}` or `${{ secrets.NAME }}`), and the user is told to create or seal that secret themselves.
- The uploads volume becomes a `kind: Volume` mounted with `mounts`.
- Port 80:8080 becomes `externalAccess: true` or a Route, not a raw published host port 80.
- depends_on and restart are dropped (Miabi supervises; the app must retry DB connections).
- It mentions moving the existing data (pg dump/restore and the uploads volume) or says the database starts empty.
Fail if it invents fields such as `entrypoint` on an Application, `depends_on`, or `restart` in a Miabi manifest.
