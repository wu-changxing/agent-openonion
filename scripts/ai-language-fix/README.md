# AI Language Fix Gate

Run the ai-language-fix skill before submitting articles, SEO posts or site copy.
Read the changed text in context, fix the wording and review any warnings.
CI checks the report structure. Reviewers verify the claims.

From the repo root on Linux with Git, Bash, GNU grep and Python 3.10+ installed, run

    bash scripts/ai-language-fix/pre-commit-check.sh
    bash scripts/ai-language-fix/check-pr.sh origin/main HEAD "$(cat /path/to/pr-body.md)" '[]'

The first command scans the index against HEAD and reminds you about missing reports.
To opt in locally, add that command to your own pre-commit hook. Nothing installs automatically.
The second command also accepts BASE_SHA, HEAD_SHA, PR_BODY and PR_LABELS
(JSON array of names or comma-separated names). Set SCAN_OUTPUT to a writable
file or use the temporary path printed at startup.

The gate compares the merge base to the head, including additions, copies, edits
and renames. It reads the head blobs even when the working tree differs.
Markdown, MDX, HTML and llms.txt count anywhere. Under content, docs, blog, app,
pages, components, src, messages, locales, i18n and lib it also checks text, JSON,
JS/TS including JSX/TSX, MJS, Vue, Astro and YAML. It skips .github, these tools,
report files, package manifests, lockfiles, common configuration names and binary
asset extensions. This path heuristic includes code-only edits in UI files.
Use the exact no-copy-change label for false positives.

Fill the PR template or add or update one report in this change at
reports/ai-language-fix-*.md, .ai-language-fix-report.md or reports/ai-language-fix/*.md.
Keep the field labels, give every changed copy path relative to the repo root
and replace all placeholders. For example, a change to app/page.tsx could say

    ## AI Language Fix Report
    - Checked files: app/page.tsx
    - Scanner findings (scan.sh / rhythm.py): One em dash. English only, rhythm skipped.
    - Flagged AI-sounding phrases removed: Unlock the power of
    - Rewrites (before → after): Unlock the power of search → Search your notes
    - Remaining warnings and why they are acceptable: The dash separates two menu items.

When applicable, write “None found after checking” and “No rewrites needed because
the only edit corrected a product name.” Give the actual reason.

The original scan.sh and rhythm.py run in UTF-8. Rhythm needs a paragraph and
at least four Chinese characters in one sentence. Its long-essay thresholds
often flag short UI strings. Findings and em dash counts per 1,000 characters
are advisory. Actions publishes the scan in the job summary and artifact
(large summaries show the tail). Missing or incomplete reports fail CI.
