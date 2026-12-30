#!/usr/bin/env python3
"""Block a commit whose staged files contain a name from the project list.

Prints the file and line, never the name. Public projects are blocked too,
because this repo shouldn't list the user's projects. Turn it on with:
git config core.hooksPath .githooks
"""
import subprocess
import sys
from pathlib import Path

import check_names


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def main():
    try:
        projects = check_names.load(check_names.config_path())
        if projects is None:
            print("no project list yet, so staged files weren't checked for names")
            return 0
        top = Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve()
        terms = [t for p in projects
                 if not p.get("path") or Path(p["path"]).expanduser().resolve() != top
                 for t in [*check_names.names(p), *p.get("never_mention", [])]]
        found = []
        for name in git("diff", "--cached", "--name-only", "--diff-filter=d", "-z").decode().split("\0"):
            if not name:
                continue
            content = git("show", f":{name}").decode(errors="replace")
            if any(check_names.find(t, name) for t in terms):
                found.append(f"{name}: in the file name")
            found += [f"{name}:{n}" for n in sorted({n for t in terms for n in check_names.find(t, content)})]
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"could not check staged files: {error}", file=sys.stderr)
        return 1
    if found:
        print("commit blocked, a name from your project list is in:\n" + "\n".join(found), file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
