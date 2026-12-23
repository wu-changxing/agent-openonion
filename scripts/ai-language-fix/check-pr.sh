#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C.UTF-8
cd "$(git rev-parse --show-toplevel)"
output=${SCAN_OUTPUT:-$(mktemp)}
echo "Scan output: $output"
export PR_BODY="${3-${PR_BODY-}}" PR_LABELS="${4-${PR_LABELS-}}"
base=${1:-${BASE_SHA:-origin/main}}
head=${2:-${HEAD_SHA:-HEAD}}

# Keep scanner text out of Actions command processing and Markdown markup.
summary() {
  if [[ -n ${GITHUB_STEP_SUMMARY:-} ]]; then
    {
      printf '### AI Language Fix Gate\n\n'
      if (( $(wc -c < "$output") > 950000 )); then
        echo "Large scan. See the full output in the ai-language-fix-output artifact."
        tail -c 5000 "$output" | sed 's/^/    /'
      else
        sed 's/^/    /' "$output"
      fi
    } >> "$GITHUB_STEP_SUMMARY"
  fi
}
trap summary EXIT
python3 -u scripts/ai-language-fix/gate.py "$base" "$head" 2>&1 |
  tee "$output" | sed 's/^/| /'
