#!/usr/bin/env python3
"""Remember what the user already posted, including outside this skill.

  history.py import PATH        LinkedIn's data export: the .zip, its folder,
                                or the Shares CSV inside it
  history.py import-buffer FILE...
                                saved results of Buffer's list_posts tool, one
                                file per page
  history.py add FILE [--date YYYY-MM-DD] [--link URL]
                                one old post the user pasted, or a note about
                                what it covered; "-" reads stdin
  history.py find [TERM]...     earlier posts about these projects or words;
                                with no term, about every public project
  history.py list               every earlier post, newest first
  history.py voice              recent posts the user wrote without this skill

A term that names a listed project also finds its aliases. This never contacts
LinkedIn or Buffer. Data is stored next to the drafts, in history/posts.json.
"""
import argparse
import csv
import fcntl
import io
import json
import os
import re
import sys
import tomllib
import zipfile
from datetime import date
from pathlib import Path

import check_names
import posts

SHARES = re.compile(r"shares.*\.csv", re.IGNORECASE)
SHOWN = 600
BY_HAND = "added by hand"
ELSEWHERE = "Buffer, posted elsewhere"
VOICE_POSTS, VOICE_LETTERS = 5, 200


class Problem(Exception):
    pass


def history_file():
    return posts.data_dir() / "history/posts.json"


def load():
    try:
        return json.loads(history_file().read_text())
    except FileNotFoundError:
        return {"posts": []}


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


def same_post(a, b):
    """Compare by link, then by text. Sources can shorten links or cut the end."""
    if a["link"] and a["link"] == b["link"]:
        return True
    one, two = sorted((check_names.key(re.sub(r"https?://\S+|lnkd\.in/\S+", "", p["text"]))
                       for p in (a, b)), key=len)
    return one == two if len(one) < 120 else two.startswith(one)


def merge(old, new):
    """Add posts. A known one is joined with its new copy, keeping the best text."""
    result = list(old)
    for post in new:
        copies = [post, *(p for p in result if same_post(p, post))]
        best = max(copies, key=lambda p: (p["source"] != BY_HAND, len(p["text"])))
        joined = {}
        for copy in [*copies, best]:
            joined.update({k: v for k, v in copy.items() if v or k not in joined})
        result = [p for p in result if not any(p is c for c in copies)] + [joined]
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
    data["exported"] = max(data.get("exported", ""), newest)
    store(data)
    print(f"read {len(new)} posts, {len(data['posts']) - before} of them new")
    if empty:
        print(f"{empty} had no text, such as plain reposts, and were left out")


def buffer_posts(value):
    """Find the posts in a list_posts result, however it is wrapped."""
    if isinstance(value, list):
        return [p for v in value for p in buffer_posts(v)]
    if not isinstance(value, dict):
        return []
    if value.get("type") == "text" and "status" not in value:  # a saved tool result
        return buffer_posts(json.loads(value["text"]))
    if "status" in value and "text" in value:
        return [value]
    return [p for v in value.values() for p in buffer_posts(v)]


def import_buffer(paths):
    found = [p for path in paths for p in buffer_posts(json.loads(Path(path).read_text()))]
    pages = [Path(p).read_text() for p in paths]
    if not found and not all(re.search(r'\[\s*\]', page) for page in pages):
        raise Problem("no posts recognized; save the result of list_posts as it came")
    new = []
    for p in found:
        channel = p.get("channel") if isinstance(p.get("channel"), dict) else {}
        service = p.get("channelService") or channel.get("service") or "linkedin"
        if p["status"] != "sent" or service != "linkedin" or not (p["text"] or "").strip():
            continue
        # createdAt can be the day Buffer imported the post, so it isn't used.
        new.append({"date": p.get("sentAt") or p.get("dueAt") or "",
                    "text": p["text"].replace("\r\n", "\n").strip(),
                    "link": clean_link(p.get("externalLink") or ""),
                    "source": ELSEWHERE if p.get("via") == "network" else "Buffer"})
    data = load()
    before = len(data["posts"])
    data["posts"] = merge(data["posts"], new)
    data["buffer"] = date.today().isoformat()
    store(data)
    print(f"read {len(new)} posts sent to LinkedIn, {len(data['posts']) - before} of them new")


def add(args):
    text = (sys.stdin.read() if args.file == "-" else Path(args.file).read_text()).strip()
    if not text:
        raise Problem("paste the post, or write what it covered; a link alone can't be read")
    if args.date:
        date.fromisoformat(args.date)
    data = load()
    data["posts"] = merge(data["posts"], [{"date": args.date, "text": text,
                                           "link": clean_link(args.link), "source": BY_HAND}])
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
    exported, buffer = data.get("exported"), data.get("buffer")
    lines = [f"LinkedIn export: {'from ' + exported if exported else 'not imported'}.",
             f"Buffer: {'last read ' + buffer if buffer else 'not read'}."]
    listed = any(p["source"].startswith("Buffer") for p in data["posts"])
    if not exported and listed and buffer == date.today().isoformat():
        lines.append("Buffer may miss some posts. If nothing was found, say so and go on without asking.")
    elif not exported:
        lines.append("Older posts may be missing, so ask the user if nothing was found.")
    elif not buffer or buffer < exported:
        lines.append("Posts made elsewhere after the export are missing.")
    return "\n".join(lines)


def voice():
    path = check_names.config_path()
    if path.exists() and tomllib.loads(path.read_text()).get("voice_sample") is False:
        print("the user doesn't want old posts used as a voice sample")
        return
    # Posts with "about" came from this skill, so they aren't the user's own voice.
    own = [p for p in earlier() if p["source"] in ("export", ELSEWHERE) and "about" not in p
           and len(p["text"]) >= VOICE_LETTERS][:VOICE_POSTS]
    for post in own:
        show(post, 3000)
    if not own:
        print("no posts by the user yet")


def show(post, limit=SHOWN):
    text = post["text"]
    print(f"- {post['date'][:10] or 'no date'} ({post['source']}) {post['link']}".rstrip())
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
    commands.add_parser("import-buffer").add_argument("paths", nargs="+")
    commands.add_parser("voice")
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
            elif args.command == "import-buffer":
                import_buffer(args.paths)
            elif args.command == "voice":
                voice()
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
