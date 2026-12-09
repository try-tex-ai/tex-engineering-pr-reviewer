#!/usr/bin/env bash
# Fetches a GitHub pull request for review: its details, its diff and a
# checkout of its head, into a new directory it prints.
#
#   fetch.sh <https://github.com/owner/name/pull/N | owner/name#N>
#
# It reads with plain curl and git. With the org's GitHub tool, Tex's
# proxy adds the App's token to these requests; without it they go with
# none, and only public repositories answer.
set -euo pipefail

ref=${1:-}
if [[ $ref =~ ^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/pull/([0-9]+)([/?#].*)?$ ]] ||
  [[ $ref =~ ^([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)(#|/pull/)([0-9]+)$ ]]; then
  owner=${BASH_REMATCH[1]}
  name=${BASH_REMATCH[2]}
  if [[ $ref == https://* ]]; then num=${BASH_REMATCH[3]}; else num=${BASH_REMATCH[4]}; fi
else
  echo "usage: fetch.sh <https://github.com/owner/name/pull/N | owner/name#N>" >&2
  exit 2
fi
name=${name%.git}
for part in "$owner" "$name"; do
  if [[ $part == .* ]]; then
    echo "fetch.sh: $owner/$name is not a repository name" >&2
    exit 2
  fi
done

dir=$(mktemp -d "${TMPDIR:-/tmp}/pr-${owner}-${name}-${num}-XXXX")
api="https://api.github.com/repos/$owner/$name/pulls/$num"
notes=()

# The details: title, author, base, head, and the description.
if curl -fsSL --max-time 30 -H 'Accept: application/vnd.github+json' \
  -o "$dir/pr.json" "$api" 2>"$dir/pr.err" &&
  python3 -c 'import json,sys; json.load(open(sys.argv[1]))["head"]["sha"]' "$dir/pr.json" 2>>"$dir/pr.err"; then
  :
else
  notes+=("details: GitHub's API refused ($(tr -d '\n' <"$dir/pr.err" | cut -c1-200)); no title, description or base. A private repository needs the GitHub tool, and the API allows 60 requests an hour without a token.")
  rm -f "$dir/pr.json"
fi

# The diff, as GitHub shows it on the pull request.
if curl -fsSL --max-time 60 -H 'Accept: application/vnd.github.diff' \
  -o "$dir/diff.patch" "$api" 2>/dev/null; then
  :
elif curl -fsSL --max-time 60 -o "$dir/diff.patch" \
  "https://github.com/$owner/$name/pull/$num.diff" 2>/dev/null; then
  notes+=("diff: from github.com's .diff, since the API refused it.")
else
  notes+=("diff: neither the API nor github.com gave one.")
  rm -f "$dir/diff.patch"
fi

# The head, checked out, to read the code around each change.
export GIT_TERMINAL_PROMPT=0
git init -q "$dir/checkout"
if git -C "$dir/checkout" fetch -q --depth 1 \
  "https://github.com/$owner/$name.git" "refs/pull/$num/head" 2>"$dir/git.err"; then
  git -C "$dir/checkout" -c advice.detachedHead=false checkout -q FETCH_HEAD
  head=$(git -C "$dir/checkout" rev-parse HEAD)
else
  notes+=("checkout: git could not fetch the head ($(tr -d '\n' <"$dir/git.err" | cut -c1-200)).")
  head=""
fi

DIR="$dir" HEAD_SHA="$head" REVIEW_PY="$(dirname "$0")/review.py" python3 - "${notes[@]+"${notes[@]}"}" <<'PY'
import json, os, re, sys

d = os.environ["DIR"]
head = os.environ["HEAD_SHA"]
notes = sys.argv[1:]
pr = None
if os.path.exists(f"{d}/pr.json"):
    pr = json.load(open(f"{d}/pr.json"))
    with open(f"{d}/body.md", "w") as f:
        f.write(pr.get("body") or "(no description)")
        f.write("\n")
    if head and pr["head"]["sha"] != head:
        notes.append(f"checkout: the head moved since GitHub's details were read ({pr['head']['sha'][:7]} there, {head[:7]} checked out).")
    print(f"{pr['title']}")
    print(f"{pr['html_url']}")
    print(f"by {pr['user']['login']} ({pr.get('author_association', '?')}), {pr['state']}"
          f"{', draft' if pr.get('draft') else ''}{', merged' if pr.get('merged_at') else ''}")
    print(f"{pr['base']['ref']} <- {pr['head']['label']}, head {pr['head']['sha']}")
    print(f"{pr['changed_files']} files, +{pr['additions']} -{pr['deletions']}")
elif head:
    print(f"head {head}")

if os.path.exists(f"{d}/diff.patch"):
    import subprocess
    listed = subprocess.run([sys.executable, os.environ["REVIEW_PY"], "files", f"{d}/diff.patch"],
                            capture_output=True, text=True, check=True).stdout
    open(f"{d}/files.txt", "w").write(listed)
    rows = [l.split("\t") for l in listed.splitlines()]
    total = sum(int(a[1:]) + int(r[1:]) for a, r, _ in rows)
    print(f"diff: {len(rows)} files, {total} changed lines")

print()
print(f"In {d}:")
for name, what in [("body.md", "the description"), ("pr.json", "GitHub's details"),
                   ("diff.patch", "the diff"), ("files.txt", "changed lines per file"),
                   ("checkout", "the head, checked out")]:
    p = f"{d}/{name}"
    if (name == "checkout" and head) or (name != "checkout" and os.path.exists(p)):
        print(f"  {p}  {what}")
for n in notes:
    print(f"NOTE {n}")
PY
