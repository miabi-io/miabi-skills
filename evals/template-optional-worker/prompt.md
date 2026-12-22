---
name: template-optional-worker
tags:
- marketplace
- template
max_turns: 15
timeout_seconds: 300
allowed_tools:
- Read
- Glob
- Grep
- Skill
---

I maintain an open-source app called Pulse (image `ghcr.io/acme/pulse:2.3.1`, listens on 8080, needs PostgreSQL). It can run its background jobs in-process, or in a separate worker container from the same image started with `pulse worker`. I want Miabi users to install it in one click and choose whether they get the separate worker. The SMTP password should come from a secret the user already keeps in their workspace. Write the template, and tell me how to get it into the public catalog.
