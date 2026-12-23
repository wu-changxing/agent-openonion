"""File selection, advisory scanners and structured report validation."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOTS = set("content docs blog app pages components src messages locales i18n lib".split())
TEXT = set(".txt .json .ts .tsx .js .jsx .mjs .vue .astro .yaml .yml".split())
REPORT = re.compile(r"(?:\.ai-language-fix-report|reports/ai-language-fix[-/][^/]+)\.md")


def is_copy(name):
    path = Path(name.lower())
    if name.lower().startswith((".github/", "scripts/ai-language-fix/")):
        return False
    if path.suffix in {".md", ".mdx", ".html", ".htm"}:
        return True
    if (path.name in {"package.json", "composer.json", "npm-shrinkwrap.json", "pnpm-workspace.yaml", "robots.txt"}
            or re.search(r"(?:^|[-.])lock\.|\.config\.|^\.?(?:eslintrc|prettierrc|babelrc)\.|^(?:tsconfig|jsconfig|config)\.|\.d\.ts$", path.name)):
        return False
    return path.name == "llms.txt" or (path.parts[0] in ROOTS and path.suffix in TEXT)


def scan(name, data):
    text = data.decode("utf-8", errors="replace")
    count = text.count("—")
    print(f"\n{name}: {count} em dashes ({1000 * count / max(len(text), 1):.2f} per 1000 characters)")
    # Use a regular temporary file, never follow a path supplied by a PR.
    with tempfile.NamedTemporaryFile(suffix=Path(name).suffix) as snapshot:
        snapshot.write(data)
        snapshot.flush()
        subprocess.run(["bash", HERE / "scan.sh", snapshot.name], check=True)
        prose = text.split("**注释")[0].split("还有几件事没有核到")[0]
        paragraphs = any(line.strip() and not line.startswith(("#", "!", "|", "---", "- ", "> "))
                         for line in prose.splitlines())
        sentences = re.split("[。！？]", prose)
        if paragraphs and any(len(re.findall(r"[\u4e00-\u9fa5]", s)) >= 4 for s in sentences):
            result = subprocess.run(["python3", HERE / "rhythm.py", snapshot.name])
            if result.returncode:
                print(f"rhythm.py exited {result.returncode} (advisory)")
        else:
            print("rhythm.py skipped: not Chinese prose")


def valid_report(text, files, body=False):
    text = re.sub(r"<!--.*?(?:-->|\Z)", "", text, flags=re.S)
    heading = re.search(r"(?im)^##[ \t]+AI Language Fix Report[ \t]*\r?$", text)
    if heading:
        text = text[heading.end():]
    elif body:
        return False
    text = re.split(r"(?im)^#{1,2}\s|^Non-copy infrastructure", text)[0]
    fields = {}
    current = None
    for line in text.splitlines():
        line = line.strip().lstrip("-*+ ").replace("**", "").replace(chr(96), "")
        match = re.match(r"(?i)^(checked files|scanner findings|flagged (?:AI-sounding )?phrases(?: removed)?|rewrites|remaining warnings)\b[^:：]*[:：](.*)", line)
        if match:
            current = match[1].lower().split()[0]
            fields[current] = match[2].strip()
        elif current and line:
            fields[current] += "\n" + line
    checked, flagged, rewrites = (fields.get(k, "").strip() for k in ("checked", "flagged", "rewrites"))
    for value in (checked, flagged, rewrites):
        if (not re.search(r"\w", value) or re.search(r"(?i)\b(?:TODO|TBD|FIXME|placeholder)\b|<[^>]+>", value)
                or re.fullmatch(r"(?i)(?:n/?a|none|ok|done|yes|no|before|after)[.!]?", value)):
            return False
    if not all(re.search(r"(?<![\w./-])" + re.escape(f) + r"(?![\w./-])", checked) for f in files):
        return False
    if re.fullmatch(r"(?i)\W*(?:phrases?|removed|checked|no issues|clean|example|fill in)\W*", flagged):
        return False
    if re.match(r"(?i)^none\b", flagged) and not re.search(r"(?i)check|review|scan|read", flagged):
        return False
    if re.match(r"(?i)^no rewrites needed\b", rewrites):
        reason = re.sub(r"(?i)^no rewrites needed[\s:.,—-]*(?:because\b)?", "", rewrites)
        return (len(re.findall(r"\w", reason)) >= 5
                and not re.fullmatch(r"(?i)\W*(?:reason|explain|why|none|with reason|because)\W*", reason))
    for line in rewrites.splitlines():
        pair = re.split(r"→|->|=>", line, maxsplit=1)
        if len(pair) == 2:
            before, after = [s.strip().lower() for s in pair]
            if (before != after and (before, after) != ("before", "after")
                    and all(re.search(r"\w", side) for side in (before, after))):
                return True
    return False


def git(*args):
    return subprocess.check_output(["git", *args])


def main(base, head):
    raw = os.getenv("PR_LABELS") or "[]"
    labels = json.loads(raw) if raw.lstrip().startswith("[") else re.split(r"[,\s]+", raw)
    staged = head == "--staged"
    diff = ["--cached", base] if staged else [f"{base}...{head}"]
    paths = git("diff", "--name-only", "--diff-filter=ACMR", "-z", *diff, "--")
    changed = [os.fsdecode(p) for p in paths.split(b"\0") if p]
    reports = [p for p in changed if REPORT.fullmatch(p)]
    files = [p for p in changed if p not in reports and is_copy(p)]
    if not files or "no-copy-change" in labels:
        print("no copy change — AI Language Fix report not required")
        return 0

    def read(path):
        return git("cat-file", "blob", ("" if staged else head) + ":" + path)

    for path in files:
        scan(path, read(path))
    if valid_report(os.getenv("PR_BODY", ""), files, body=True):
        print("AI Language Fix report found in PR description.")
        return 0
    for path in reports:
        if valid_report(read(path).decode("utf-8", errors="replace"), files):
            print("AI Language Fix report found in", path)
            return 0
    print("\nMissing or incomplete report. Fill ## AI Language Fix Report in the PR description "
          "or add reports/ai-language-fix-review.md. Replace placeholders and include:\n"
          "- Checked files: " + ", ".join(files) + "\n"
          "- Flagged AI-sounding phrases removed: list phrases or state None found after checking\n"
          "- Rewrites (before → after): give an actual pair or No rewrites needed with a reason.")
    return 0 if staged else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
