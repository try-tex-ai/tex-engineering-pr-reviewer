#!/usr/bin/env python3
"""Line numbers in a pull request's diff.

  diff.py lines DIFF [PATH ...]
      Each hunk of DIFF (or of the PATHs named) with the new file's line
      numbers, so a finding cites the line GitHub shows.

  diff.py files DIFF
      Lines added and removed per file.
"""

import codecs
import re
import sys



def die(msg, code=1):
    print(f"review.py: {msg}", file=sys.stderr)
    sys.exit(code)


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


def cmd_files(diff):
    for f in files_of(diff):
        print(f"+{f['added']}\t-{f['removed']}\t{f['path']}")


def main(argv):
    if len(argv) == 2 and argv[0] == "files":
        return cmd_files(argv[1])
    if len(argv) >= 2 and argv[0] == "lines":
        return cmd_lines(argv[1], argv[2:])
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
