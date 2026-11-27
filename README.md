# Operator

AI assistant that watches lead platforms and handles first-contact replies on the business owner's behalf.
Built platform-agnostic so it can extend beyond Thumbtack later (e.g. Yelp) without a rewrite.

## Design
- **Core** (this folder): platform-agnostic logic — reply rules (`agent/reply-style.md`), lead records (DynamoDB), hand-off/notify rules.
- **Platform adapters**: one per lead source, each owning that platform's detection + send mechanics.
  - Thumbtack — first adapter, live now (`app/messaging/thumbtack.py`, notes in `dev/thumbtack.md`).
  - Future: Yelp, etc. — same contract, new adapter, core stays unchanged.

## Stack
Python + FastAPI + Claude Agent SDK + DynamoDB. Layout: `app/` (runtime), `agent/` (agent prompts),
`sim/` (simulator), `db/seed/` (DynamoDB seed data), `tests/`, `sh/` (scripts), `dev/` (dev notes).
`.env.example` -> `.env` (see Secrets). Local DynamoDB runs in Docker (`sh/dynamo-local.sh`).

Run locally:
```
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
sh/start.sh          # tunnel + DynamoDB Local + app on :8000
sh/sim.sh            # or: simulator, nothing sent to Thumbtack
```
Tests: `.venv/bin/python -m unittest discover tests`. Scripts: `sh/README.md`.

AWS deployment lives in the separate repo github.com/handy-agent/operator-deploy.

## Secrets
Real secrets are not in this repo. They live git-crypt encrypted in runlife
(`~/runlife/claude-config/handyman/secrets/operator/`), and the files here are git-ignored symlinks to them.
Full scheme and key handling: `~/runlife/claude-config/git-crypt/README.md`.

| File here | What |
|---|---|
| `.env` | Anthropic key, Telegram token, DynamoDB, business info |
| `~/.cloudflared/cert.pem`, `~/.cloudflared/<tunnel>.json` | Cloudflare login + `local.handyagent.dev` tunnel creds |

- **New laptop:** pull runlife, `cd ~/runlife && git-crypt unlock ~/runlife-git-crypt.key`, then `sh/link-secrets.sh`.
- **Edit a secret:** edit the file here as usual (it's a symlink), then `/sync-runlife` in runlife to push it.
- **Add a secret:** create the file, make sure `.gitignore` covers it, add a line to `sh/link-secrets.sh`, run it
  (moves the file into runlife and leaves a symlink), then `/sync-runlife`.
- **Locked runlife** (no key yet): the files are binary junk and `sh/link-secrets.sh` refuses to run.

## Status
See `dev/STATUS.md` (current state, next steps) and `dev/REQUIREMENTS.md` (decisions).
