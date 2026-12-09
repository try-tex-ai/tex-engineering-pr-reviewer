#!/usr/bin/env python3
"""Line numbers in a pull request's diff, and posting one review.

  review.py lines DIFF [PATH ...]
      Each hunk of DIFF (or of the PATHs named) with the new file's line
      numbers, so a finding cites the line GitHub shows.

  review.py check DIFF REVIEW
  review.py post  REF DIFF REVIEW
      REVIEW is a JSON file: {"commit": "<head sha reviewed>",
      "body": "<the review, Markdown>", "comments": [{"path": "...",
      "line": N, "body": "..."}]}. check says which comments land on
      the diff; post sends the review to GitHub as a comment, never an
      approval or a request for changes. A comment on a line outside the
      diff, which GitHub refuses, goes at the end of the body instead.
      REF is owner/name#N or the pull request's link.
"""

import codecs
import json
import os
import re
import subprocess
import sys
import tempfile

MAX_COMMENTS = 10
MAX_BODY = 60000
REF = [
    re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/pull/([0-9]+)(?:[/?#].*)?$"),
    re.compile(r"^([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)(?:#|/pull/)([0-9]+)$"),
]


def die(msg, code=1):
    print(f"review.py: {msg}", file=sys.stderr)
    sys.exit(code)


def parse_ref(ref):
    for r in REF:
        m = r.match(ref)
        if m:
            owner, name, num = m.group(1), m.group(2).removesuffix(".git"), m.group(3)
            if owner.startswith(".") or name.startswith("."):
                break
            return owner, name, num
    die(f"{ref!r} is not owner/name#N or a pull request's link", 2)


def unquote(path):
    """A path as git writes it in a header: C-quoted when it has unusual bytes."""
    path = path.rstrip("\t")
    if path.startswith('"') and path.endswith('"'):
        path = codecs.escape_decode(path[1:-1].encode())[0].decode("utf-8", "replace")
    return path


def strip_side(path):
    return path[2:] if path[:2] in ("a/", "b/") else path


def files_of(diff_path):
    """[(path, added, removed, hunks)] in the diff's order, each hunk
    (header, [(new_line or None, mark, text)]) for the new side. A
    deleted file is named by its old path."""
    out, cur, hunk, new, left = [], None, None, 0, [0, 0]
    for raw in open(diff_path, errors="replace"):
        line = raw.rstrip("\n")
        if line.startswith("diff --git "):
            # The header's own paths are ambiguous with spaces; the
            # ---, +++ and rename lines that follow name the file.
            m = re.match(r'^diff --git (?:"?a/)(.*?)"? (?:"?b/)(.*?)"?$', line)
            cur = {"path": m.group(2) if m else line[11:], "old": None, "added": 0, "removed": 0, "hunks": []}
            out.append(cur)
            hunk = None
            continue
        if cur is None:
            continue
        if hunk is None or left == [0, 0]:
            hunk = None
            if line.startswith("--- "):
                p = unquote(line[4:])
                if p != "/dev/null":
                    cur["old"] = strip_side(p)
                continue
            if line.startswith("+++ "):
                p = unquote(line[4:])
                cur["path"] = strip_side(p) if p != "/dev/null" else cur["old"] or cur["path"]
                continue
            if line.startswith("rename to "):
                cur["path"] = unquote(line[10:])
                continue
            m = re.match(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
            if m:
                new = int(m.group(2))
                left = [int(m.group(1) or 1), int(m.group(3) or 1)]
                hunk = (line, [])
                cur["hunks"].append(hunk)
            continue
        if line.startswith("\\"):
            continue
        mark, text = (line[:1] or " "), line[1:]
        if mark == "-":
            hunk[1].append((None, "-", text))
            cur["removed"] += 1
            left[0] -= 1
        elif mark == "+":
            hunk[1].append((new, "+", text))
            cur["added"] += 1
            new += 1
            left[1] -= 1
        else:
            hunk[1].append((new, " ", text))
            new += 1
            left[0] -= 1
            left[1] -= 1
    return out


def hunks(diff_path):
    return {f["path"]: f["hunks"] for f in files_of(diff_path)}


def commentable(files):
    return {(p, n) for p, hs in files.items() for _, ls in hs for n, _, _ in ls if n}


def cmd_lines(diff, paths):
    files = hunks(diff)
    for p in paths:
        if p not in files:
            die(f"{p} is not in the diff; its files are in files.txt")
    for p in paths or files:
        print(f"== {p}")
        for header, ls in files[p]:
            print(header)
            for n, mark, text in ls:
                print(f"{'' if n is None else n:>6} {mark} {text}")


def load_review(path):
    try:
        r = json.load(open(path))
    except (OSError, ValueError) as e:
        die(f"{path}: {e}")
    if not isinstance(r, dict) or not isinstance(r.get("body"), str) or not r["body"].strip():
        die("the review needs a body")
    if not re.fullmatch(r"[0-9a-f]{40}", str(r.get("commit", ""))):
        die("the review needs commit: the full head sha you reviewed (fetch.sh prints it)")
    comments = r.get("comments") or []
    if not isinstance(comments, list):
        die("comments is a list")
    for c in comments:
        if not (isinstance(c, dict) and isinstance(c.get("path"), str)
                and isinstance(c.get("line"), int) and isinstance(c.get("body"), str)):
            die(f"a comment needs path, line (a number) and body: {c!r}")
    return r, comments


def split(diff, comments):
    ok = commentable(hunks(diff))
    inline, outside = [], []
    for c in comments:
        (inline if (c["path"], c["line"]) in ok and len(inline) < MAX_COMMENTS else outside).append(c)
    return inline, outside


def cmd_check(diff, review):
    _, comments = load_review(review)
    inline, outside = split(diff, comments)
    for c in inline:
        print(f"inline  {c['path']}:{c['line']}")
    for c in outside:
        print(f"body    {c['path']}:{c['line']}  (not a line of the diff, or past {MAX_COMMENTS} inline)")
    return 0


def cmd_post(ref, diff, review):
    owner, name, num = parse_ref(ref)
    r, comments = load_review(review)
    inline, outside = split(diff, comments)
    body = r["body"].rstrip()
    if outside:
        body += "\n\nAlso:\n" + "\n".join(f"- `{c['path']}:{c['line']}`: {c['body']}" for c in outside)
    if len(body) > MAX_BODY:
        die(f"the review is {len(body)} characters; GitHub takes about {MAX_BODY}")

    url = f"https://api.github.com/repos/{owner}/{name}/pulls/{num}/reviews"
    done = posted(url, r["commit"])
    if done:
        print(f"already posted: a review of {owner}/{name}#{num} at {r['commit'][:7]} is on GitHub. {done}")
        return 0

    payload = {
        "commit_id": r["commit"],
        "event": "COMMENT",
        "body": body,
        "comments": [{"path": c["path"], "line": c["line"], "side": "RIGHT", "body": c["body"]} for c in inline],
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(payload, f)
    status, text = curl(["-X", "POST", "-H", "Content-Type: application/json", "--data-binary", f"@{f.name}"], url)
    os.unlink(f.name)
    if not status.startswith("2"):
        # A timeout may still have posted it: look before saying it failed.
        done = posted(url, r["commit"])
        if done:
            print(f"posted: {done}")
            return 0
        die(f"GitHub answered {status or 'nothing'}: {text.strip()[:300]}")
    link = json.loads(text).get("html_url", "")
    print(f"posted: {len(inline)} inline, {len(outside)} in the body. {link}")
    return 0


def curl(args, url):
    out = subprocess.run(
        ["curl", "-sS", "-L", "--max-time", "60", "-H", "Accept: application/vnd.github+json", *args,
         "-w", "\n%{http_code}", url],
        capture_output=True, text=True,
    )
    text, _, status = out.stdout.rpartition("\n")
    if out.returncode != 0:
        return "", out.stderr
    return status, text


def posted(url, commit):
    """The link of a review on commit by a bot (the App) already posted, if any."""
    status, text = curl([], url + "?per_page=100")
    if not status.startswith("2"):
        return None
    for rv in json.loads(text):
        if rv.get("commit_id") == commit and (rv.get("user") or {}).get("type") == "Bot" and rv.get("state") == "COMMENTED":
            return rv.get("html_url", "")
    return None


def cmd_files(diff):
    for f in files_of(diff):
        print(f"+{f['added']}\t-{f['removed']}\t{f['path']}")


def main(argv):
    if len(argv) == 2 and argv[0] == "files":
        return cmd_files(argv[1])
    if len(argv) >= 2 and argv[0] == "lines":
        return cmd_lines(argv[1], argv[2:])
    if len(argv) == 3 and argv[0] == "check":
        return cmd_check(argv[1], argv[2])
    if len(argv) == 4 and argv[0] == "post":
        return cmd_post(argv[1], argv[2], argv[3])
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
