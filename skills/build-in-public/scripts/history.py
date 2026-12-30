#!/usr/bin/env python3
"""Remember what the user already posted, including outside this skill.

  history.py import PATH        LinkedIn's data export: the .zip, its folder,
                                or the Shares CSV inside it
  history.py add FILE [--date YYYY-MM-DD] [--link URL]
                                one old post the user pasted, or a note about
                                what it covered; "-" reads stdin
  history.py find [TERM]...     earlier posts about these projects or words;
                                with no term, about every public project
  history.py list               every earlier post, newest first

A term that names a listed project also finds its aliases. This never contacts
LinkedIn. Data is stored next to the drafts, in history/posts.json.
"""
import argparse
import csv
import fcntl
import io
import json
import os
import re
import sys
import zipfile
from datetime import date
from pathlib import Path

import check_names
import posts

SHARES = re.compile(r"shares.*\.csv", re.IGNORECASE)
SHOWN = 600


class Problem(Exception):
    pass


def history_file():
    return posts.data_dir() / "history/posts.json"


def load():
    try:
        return json.loads(history_file().read_text())
    except FileNotFoundError:
        return {"exported": "", "posts": []}


def store(data):
    target = history_file()
    target.parent.mkdir(mode=0o700, exist_ok=True)
    temporary = target.with_suffix(".tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    temporary.replace(target)


def clean_link(link):
    return link.strip().split("?")[0].rstrip("/")


def shares_files(path):
    """Return (contents, date) of each Shares CSV. Nothing else is opened."""
    if path.is_dir():
        found = [p for p in path.rglob("*.csv") if SHARES.fullmatch(p.name)]
        files = [(p.read_bytes(), date.fromtimestamp(p.stat().st_mtime)) for p in found]
    elif zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            files = [(z.read(i), date(*i.date_time[:3])) for i in z.infolist()
                     if SHARES.fullmatch(Path(i.filename).name)]
    else:
        files = [(path.read_bytes(), date.fromtimestamp(path.stat().st_mtime))]
    if not files:
        raise Problem("no Shares CSV in there; the export may not include posts, "
                      "or the full archive may still be on its way")
    return files


def columns(row):
    """Find the text, date and link columns, whatever their exact names."""
    headers = [check_names.key(h) for h in row]

    def first(*words):
        return next((i for w in words for i, h in enumerate(headers) if w in h), None)
    text, day = first("commentary", "text", "content"), first("date")
    if text is None or day is None:
        return None
    return text, day, first("sharelink", "permalink", "link")


def read_shares(raw):
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig", errors="replace"), newline="")))
    for start, row in enumerate(rows[:10]):  # notes may come before the header
        if found := columns(row):
            break
    else:
        raise Problem("can't find the text and date columns; the first row is: "
                      + ", ".join(rows[0] if rows else ["(empty)"]))
    text, day, link = found
    kept, empty = [], 0
    for row in rows[start + 1:]:
        if len(row) <= max(text, day):
            continue
        if not row[text].strip():
            empty += 1
            continue
        kept.append({"date": row[day].strip(), "text": row[text].replace("\r\n", "\n").strip(),
                     "link": clean_link(row[link]) if link is not None and link < len(row) else "",
                     "source": "export"})
    return kept, empty


def merge(old, new):
    """Add posts, replacing the ones already known by link or by text."""
    result = list(old)
    for post in new:
        same = [p for p in result if (post["link"] and p["link"] == post["link"])
                or check_names.key(p["text"]) == check_names.key(post["text"])]
        result = [p for p in result if p not in same] + [post]
    return result


def import_export(path):
    data, new, empty, newest = load(), [], 0, ""
    for raw, day in shares_files(path):
        kept, without_text = read_shares(raw)
        new += kept
        empty += without_text
        newest = max(newest, day.isoformat())
    before = len(data["posts"])
    data["posts"] = merge(data["posts"], new)
    data["exported"] = max(data["exported"], newest)
    store(data)
    print(f"read {len(new)} posts, {len(data['posts']) - before} of them new")
    if empty:
        print(f"{empty} had no text, such as plain reposts, and were left out")


def add(args):
    text = (sys.stdin.read() if args.file == "-" else Path(args.file).read_text()).strip()
    if not text:
        raise Problem("paste the post, or write what it covered; a link alone can't be read")
    if args.date:
        date.fromisoformat(args.date)
    data = load()
    data["posts"] = merge(data["posts"], [{"date": args.date, "text": text,
                                           "link": clean_link(args.link), "source": "added by hand"}])
    store(data)
    print("added")


def earlier():
    """Every known post, newest first: this skill's own and the imported ones."""
    own = [{"date": p.get("published", p["created"])[:10], "text": p["text"],
            "link": p.get("link", ""), "source": "this skill",
            "about": f"{p['topic']}\n{p['project']}"}
           for p in posts.all_posts() if p["status"] in ("published", "publishing", "unsure")]
    return sorted(merge(load()["posts"], own), key=lambda p: p["date"], reverse=True)


def find(term, known, projects):
    names = [term]
    for project in projects:
        if check_names.key(term) in map(check_names.key, check_names.names(project)):
            names += check_names.names(project)
    return [p for p in known
            if any(check_names.find(n, p["text"] + "\n" + p.get("about", "")) for n in names)]


def coverage():
    data = load()
    if not data["exported"]:
        return ("LinkedIn export: not imported. Posts made outside this skill may be "
                "missing, so ask the user.")
    return (f"LinkedIn export: from {data['exported']}. Posts made elsewhere after that "
            "are missing.")


def show(post, limit=SHOWN):
    text = post["text"]
    print(f"- {post['date'] or 'no date'} ({post['source']}) {post['link']}".rstrip())
    for line in (text if len(text) <= limit else text[:limit] + " [...]").splitlines():
        print(f"    {line}")


def find_all(terms):
    projects = check_names.load(check_names.config_path()) or []
    known = earlier()
    if not terms:
        terms = [check_names.names(p)[0] for p in projects if check_names.is_public(p)]
        if not terms:
            raise Problem("no public project is listed; give a project or a topic word")
    for term in terms:
        matches = find(term, known, projects)
        print(f"{term}: {len(matches)} earlier post{'' if len(matches) == 1 else 's'}")
        for post in matches:
            show(post)
    print(f"\nSearched {len(known)} posts by name. One that doesn't use the name isn't "
          "found: check \"list\" too.")
    print(coverage())


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("import").add_argument("path")
    a = commands.add_parser("add")
    a.add_argument("file")
    a.add_argument("--date", default="")
    a.add_argument("--link", default="")
    commands.add_parser("find").add_argument("terms", nargs="*")
    commands.add_parser("list")
    args = parser.parse_args(argv)
    try:
        with (posts.data_dir() / ".lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if args.command == "import":
                import_export(Path(args.path).expanduser())
            elif args.command == "add":
                add(args)
            elif args.command == "find":
                find_all(args.terms)
            else:
                for post in earlier():
                    show({**post, "text": " ".join(post["text"].split())}, 160)
                print(coverage())
    except (Problem, OSError, ValueError, csv.Error, zipfile.BadZipFile) as error:
        print(f"could not do it: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
