#!/usr/bin/env python3
"""Check project visibility and look for private names in a draft.

  check_names.py status "Project name"   prints public, private or unlisted
  check_names.py check draft.txt         also reads stdin with "-"

Exit codes: 0 fine, 1 private name found, 2 config or usage problem.
The project list is ~/.config/build-in-public/projects.toml, or the file in
BUILD_IN_PUBLIC_CONFIG. A project not marked public is private.
"""
import os
import re
import sys
import tomllib
import unicodedata
from pathlib import Path

DEFAULT_CONFIG = Path.home() / ".config/build-in-public/projects.toml"


def config_path():
    return Path(os.environ.get("BUILD_IN_PUBLIC_CONFIG") or DEFAULT_CONFIG).expanduser()


def simplify(text):
    """Lowercase and drop accents, keeping spaces and punctuation."""
    parts = unicodedata.normalize("NFKD", text)
    return "".join(c for c in parts if not unicodedata.combining(c)).casefold()


def key(name):
    return re.sub(r"[\W_]+", "", simplify(name))


def load(path):
    """Return the project list, or None if there is no config file."""
    if not path.exists():
        return None
    with path.open("rb") as f:
        projects = tomllib.load(f).get("project", [])
    if not isinstance(projects, list):
        raise ValueError("projects must be written as [[project]]")
    for number, project in enumerate(projects, 1):
        for field in ("aliases", "never_mention"):
            if not isinstance(project.get(field, []), list):
                raise ValueError(f"project {number}: {field} must be a list")
        if not names(project):
            raise ValueError(f"project {number}: needs a name or a path")
    return projects


def unlisted_folders(path, projects):
    """Folders inside project_roots that the list doesn't cover."""
    with path.open("rb") as f:
        roots = tomllib.load(f).get("project_roots", [])
    known = {key(n) for p in projects for n in names(p)}
    folders = {d.name for root in roots if (r := Path(root).expanduser()).is_dir()
               for d in r.iterdir() if d.is_dir() and not d.name.startswith(".")}
    return sorted(f for f in folders if key(f) and key(f) not in known)


def names(project):
    found = [project.get("name", ""), *project.get("aliases", [])]
    if project.get("path"):
        found.append(Path(project["path"]).name)
    return [n for n in found if key(n)]


def is_public(project):
    return project.get("visibility") == "public"


def status(projects, name):
    matches = [p for p in projects if key(name) in map(key, names(p))]
    if not matches:
        return "unlisted"
    return "public" if all(map(is_public, matches)) else "private"


def find(term, text):
    """Find a term whatever its case, accents or separators."""
    letters = key(term)
    if not letters:
        return []
    pattern = r"[\W_]{0,3}".join(map(re.escape, letters))
    if len(letters) < 6:  # short names must be whole words
        pattern = rf"(?<![^\W_]){pattern}(?![^\W_])"
    simple = simplify(text)
    return [simple.count("\n", 0, m.start()) + 1 for m in re.finditer(pattern, simple)]


def check(projects, text):
    problems = set()
    for project in projects:
        blocked = [(n, "never_mention") for n in project.get("never_mention", [])]
        if not is_public(project):
            blocked += [(n, "private project") for n in names(project)]
        for term, reason in blocked:
            problems.update((line, term, reason) for line in find(term, text))
    return sorted(problems)


def main(args):
    if len(args) != 2 or args[0] not in ("status", "check"):
        print(__doc__, file=sys.stderr)
        return 2
    path = config_path()
    try:
        projects = load(path)
        if args[0] == "status":
            print(status(projects or [], args[1]))
            return 0
        text = sys.stdin.read() if args[1] == "-" else Path(args[1]).read_text()
    except (OSError, ValueError) as error:
        print(f"could not check: {error}", file=sys.stderr)
        return 2
    if projects is None:
        print("no project list yet, so no names were checked")
        return 0
    problems = check(projects, text)
    for line, term, reason in problems:
        print(f"line {line}: {term} ({reason})")
    for folder in unlisted_folders(path, projects):
        for line in find(folder, text):
            print(f"warning, line {line}: {folder} is a project folder that isn't listed")
    if not problems:
        print("no private names found")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
