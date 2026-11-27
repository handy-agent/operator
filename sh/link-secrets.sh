#!/bin/bash
# link-secrets.sh
# Finds this repo from the script's own location; runlife is expected at ~/runlife.
# What it does: Symlinks Operator's secrets to their git-crypt-encrypted copies in runlife
#   (~/runlife/claude-config/handyman/secrets/): .env, and the cloudflared login + tunnel credentials
#   in ~/.cloudflared/. Logic lives in runlife's claude-config/git-crypt/sh/link-secrets.sh.
# When it runs: once per laptop, after runlife is pulled and `git-crypt unlock`-ed. Safe to rerun.
# What calls it: Roman / Claude, by hand.

set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"   # this repo, wherever it is cloned

"$HOME/runlife/claude-config/git-crypt/sh/link-secrets.sh" \
  "$REPO/.env|operator/.env" \
  "$HOME/.cloudflared/cert.pem|cloudflared/cert.pem" \
  "$HOME/.cloudflared/a6458056-a189-4351-b0a6-2e1c58dc900c.json|cloudflared/a6458056-a189-4351-b0a6-2e1c58dc900c.json"
