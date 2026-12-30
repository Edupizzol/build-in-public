#!/usr/bin/env python3
"""List recent work in projects marked public.

  collect.py [days]     defaults to 7

Reads only projects with visibility = "public" in projects.toml, and only the
user's own commits. Lines that mention a private name are left out.
Exit codes: 0 listed something, 3 no public project, 2 config problem.
"""
import os
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import check_names

DOCS = (".md", ".rst", ".txt")
MAX_COMMITS = 40


def git(folder, *args):
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}
    result = subprocess.run(["git", "--no-pager", "-C", str(folder), *args], env=env,
                            capture_output=True, text=True, errors="replace", timeout=20)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "git failed")
    return result.stdout


def private_paths(projects):
    return [Path(p["path"]).expanduser().resolve()
            for p in projects if p.get("path") and not check_names.is_public(p)]


def skip_reason(folder, private):
    """Why a public project can't be read, or None."""
    if not folder.is_dir():
        return "folder not found"
    for other in private:
        if other == folder or other in folder.parents or folder in other.parents:
            return "its folder overlaps a private project"
    try:
        top = Path(git(folder, "rev-parse", "--show-toplevel").strip()).resolve()
    except RuntimeError:
        return "not a git repo"
    if top != folder:
        # A folder inside a bigger repo, such as a home folder under git.
        return "not the root of its own git repo"
    return None


def activity(folder, days):
    since = f"--since={days} days ago"
    authors = []
    for field in ("user.email", "user.name"):
        try:
            value = git(folder, "config", field).strip()
        except RuntimeError:
            continue
        if value:
            authors.append(f"--author={value}")
    if not authors:
        raise RuntimeError("no git user is set, so your commits can't be told apart")
    lines = git(folder, "log", "--all", "--no-merges", "--fixed-strings", since, *authors,
                f"--max-count={MAX_COMMITS}", "--date=short", "--format=%ad %s").splitlines()
    found = [f"commit {line}" for line in lines]
    files = git(folder, "log", "--all", "--no-merges", "--fixed-strings", since, *authors,
                "--name-only", "--format=").splitlines()
    found += [f"doc changed: {f}" for f in sorted(set(files)) if f.lower().endswith(DOCS)]
    tags = git(folder, "for-each-ref", "refs/tags", "--sort=-creatordate", "--count=5",
               "--format=%(creatordate:short) %(refname:short)").splitlines()
    return found + [f"tag {t}" for t in tags if recent(t[:10], days)]


def recent(day, days):
    try:
        return date.fromisoformat(day) >= date.today() - timedelta(days=days)
    except ValueError:
        return False


def main(args):
    try:
        days = int(args[0]) if args else 7
        projects = check_names.load(check_names.config_path()) or []
    except (OSError, ValueError) as error:
        print(f"could not read the project list: {error}", file=sys.stderr)
        return 2
    public = [p for p in projects if check_names.is_public(p) and p.get("path")]
    if not public:
        print("no project is marked public, so ask the user for a topic")
        return 3
    private = private_paths(projects)
    for project in public:
        folder = Path(project["path"]).expanduser().resolve()
        print(f"\n## {project.get('name') or folder.name}")
        try:
            reason = skip_reason(folder, private)
            lines = [] if reason else activity(folder, days)
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
            reason, lines = str(error), []
        if reason:
            print(f"skipped: {reason}")
            continue
        shown = [line for line in lines if not check_names.check(projects, line)]
        print("\n".join(shown) or f"nothing in the last {days} days")
        if len(shown) < len(lines):
            print(f"({len(lines) - len(shown)} lines left out because of private names)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
