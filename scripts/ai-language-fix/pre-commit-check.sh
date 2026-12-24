#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
# Scan the index, including partially staged files. A missing report is advisory here.
exec bash scripts/ai-language-fix/check-pr.sh HEAD --staged
