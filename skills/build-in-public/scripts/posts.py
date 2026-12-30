#!/usr/bin/env python3
"""Keep drafts, approvals and history on this computer. Never publishes.

  posts.py save FILE --topic T --language pt+en [--project P] [--account A]
                [--network linkedin] [--route manual] [--channel ID] [--media F]...
  posts.py show ID              print the exact post and its fingerprint
  posts.py approve ID PRINT     record the user's yes to exactly that post
  posts.py claim ID             use the approval, once, right before sending
  posts.py upload ID NUMBER --asset ASSET --url URL
                                send one approved file to Buffer's upload address
  posts.py done ID [--link URL] it is published
  posts.py unsure ID            sending ended without a clear answer
  posts.py release ID           it was certainly not sent; needs a new yes
  posts.py drop ID              the user doesn't want it
  posts.py recent               last 30 days, for choosing topics
  posts.py today                what already happened today

Data is in ~/.local/share/build-in-public, or BUILD_IN_PUBLIC_DATA.
"""
import argparse
import fcntl
import hashlib
import json
import os
import re
import secrets
import shutil
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

import check_names
import media
import platforms

DEFAULT_DATA = Path.home() / ".local/share/build-in-public"
GATE_SECONDS = 60
UPLOAD_ADDRESS = re.compile(r"https://uploads\.buffer\.com/[^\s@\\]+")


class Refused(Exception):
    pass


def data_dir():
    folder = Path(os.environ.get("BUILD_IN_PUBLIC_DATA") or DEFAULT_DATA).expanduser()
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    return folder


def post_file(post_id):
    if not post_id.replace("-", "").isalnum():
        raise Refused("that is not a post ID")
    return data_dir() / f"{post_id}.json"


def load(post_id):
    try:
        return json.loads(post_file(post_id).read_text())
    except FileNotFoundError:
        raise Refused(f"no post {post_id}") from None


def store(post):
    target = post_file(post["id"])
    temporary = target.with_suffix(".tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w") as f:
        json.dump(post, f, ensure_ascii=False, indent=1)
    temporary.replace(target)


def all_posts():
    return sorted((json.loads(p.read_text()) for p in data_dir().glob("*.json")),
                  key=lambda p: p["created"])


def file_hash(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        raise Refused(f"can't read media file {path}") from None


def fingerprint(post):
    """Changes if anything the reader or the account would see changes."""
    parts = [post[k] for k in ("network", "route", "account", "channel", "language", "text")]
    parts.append([[m["path"], file_hash(m["path"])] for m in post["media"]])
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:16]


def expired(post):
    return date.today() > date.fromisoformat(post["created"][:10]) + timedelta(days=1)


def verify(post):
    """Run every check that must still pass right before sending."""
    projects = check_names.load(check_names.config_path())
    problems = platforms.check(post)
    if projects is not None:
        if post["project"] and check_names.status(projects, post["project"]) == "private":
            problems.append("the project is marked private")
        problems += [f"line {line}: {term} ({reason})"
                     for line, term, reason in check_names.check(projects, post["text"])]
        for m in post["media"]:
            if check_names.check(projects, Path(m["path"]).name):
                problems.append("a media file name contains a private name")
    if problems:
        raise Refused("; ".join(problems))
    return projects is not None


def save(args):
    text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text()
    now = datetime.now()
    post = {
        "id": f"{now:%Y%m%d}-{secrets.token_hex(3)}", "created": now.isoformat(timespec="seconds"),
        "status": "draft", "topic": args.topic, "project": args.project,
        "network": args.network, "route": args.route, "account": args.account,
        "channel": args.channel, "language": args.language,
        "text": text.replace("\r\n", "\n").strip(),
        "media": [],
    }
    if not verify(post):
        print("note: no project list yet, so no names were checked")
    post["media"] = keep_media(post["id"], args.media)
    store(post)
    show(post)
    warn_if_covered(post)


def media_folder(post_id):
    return data_dir() / "media" / post_id


def keep_media(post_id, files):
    """Check the files and copy them, so the approved ones can't change later."""
    files = [Path(f).expanduser().resolve() for f in files]
    config = check_names.config_path()
    projects = check_names.load(config)
    problems = media.set_problems(files)
    for f in files:
        try:
            blocking, notes = media.inspect(f, projects, config)
        except OSError:
            raise Refused(f"can't read media file {f}") from None
        problems += [f"{f.name}: {p}" for p in blocking]
        for note in notes:
            print(f"look at {f.name}: {note}")
    if problems:
        raise Refused("; ".join(problems))
    kept = []
    for number, f in enumerate(files, 1):
        folder = media_folder(post_id)
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        copy = folder / f"{number}-{f.name}"
        shutil.copyfile(f, copy)
        copy.chmod(0o600)
        kept.append({"path": str(copy), "kind": media.kind(f)})
    return kept


def upload(post, args):
    """Send an approved file. The claim has already used the user's yes."""
    need(post, "publishing")
    if post["route"] != "buffer" or post["approved"] != fingerprint(post):
        raise Refused("this isn't the approved post")
    if not 1 <= args.number <= len(post["media"]):
        raise Refused("there is no file with that number")
    if not UPLOAD_ADDRESS.fullmatch(args.url):
        raise Refused("that isn't Buffer's upload address")
    if not re.fullmatch(r"[0-9a-f]{24}", args.asset):
        raise Refused("that isn't an asset ID")
    item = post["media"][args.number - 1]
    path = Path(item["path"])
    with path.open("rb") as body:
        # Buffer's host refuses Python's default client name (403, error 1010).
        request = urllib.request.Request(args.url, data=body, method="PUT", headers={
            "User-Agent": "build-in-public/1.0",
            "Content-Length": str(path.stat().st_size), "Content-Type": "application/octet-stream"})
        try:
            with urllib.request.urlopen(request, timeout=300) as reply:
                asset = json.load(reply)
        except urllib.error.HTTPError as error:
            raise Refused(f"Buffer didn't accept the file (HTTP {error.code})") from None
    if asset.get("id") != args.asset or asset.get("status") == "failed":
        raise Refused("Buffer's answer isn't about this file")
    item["asset"] = args.asset
    store(post)
    print(f"uploaded {path.name}, status {asset.get('status', 'unknown')}")
    print(json.dumps(platforms.handoff(post), ensure_ascii=False, indent=1))


def warn_if_covered(post):
    import history  # it imports this file
    if not post["project"]:
        return
    projects = check_names.load(check_names.config_path()) or []
    for old in history.find(post["project"], history.earlier(), projects):
        print(f"note: already posted about {post['project']} on {old['date'] or 'an unknown date'} "
              f"{old['link']}".rstrip())


def show(post):
    print(f"ID: {post['id']}\nFingerprint: {fingerprint(post)}\nStatus: {post['status']}")
    print(platforms.preview(post))


def need(post, *statuses):
    if post["status"] not in statuses:
        raise Refused(f"this post is {post['status']}, not {' or '.join(statuses)}")


def approve(post, given):
    need(post, "draft")
    if expired(post):
        raise Refused("this draft has expired; save it again and ask again")
    if given != fingerprint(post):
        raise Refused("the post isn't the one that was shown; show it and ask again")
    verify(post)
    post.update(status="approved", approved=given)
    store(post)
    print(f"approved {post['id']}, for one use")


def claim(post):
    need(post, "approved")
    if expired(post):
        raise Refused("the approval has expired; save it again and ask again")
    if post["approved"] != fingerprint(post):
        raise Refused("something changed after the approval; show it and ask again")
    verify(post)
    if post["route"] != "manual":
        marker = data_dir() / "gate-live"
        live = marker.exists() and time.time() - marker.stat().st_mtime < GATE_SECONDS
        marker.unlink(missing_ok=True)
        if not live:
            raise Refused("the publishing gate isn't active in this session; "
                          "call the skill again, or let the user paste the post")
        for other in all_posts():
            if other["status"] == "publishing" and other["route"] != "manual":
                raise Refused(f"{other['id']} is still being sent; settle that one first")
    post["status"] = "publishing"
    store(post)
    print(json.dumps(platforms.handoff(post), ensure_ascii=False, indent=1))


def finish(post, status, link=""):
    if status == "published":
        # The user may paste a post straight from the draft.
        pasted = ("draft", "approved") if post["route"] == "manual" else ()
        need(post, "publishing", "unsure", *pasted)
    elif status == "draft":  # release
        need(post, "publishing", "unsure", "approved")
        post.pop("approved", None)
        post.pop("asked", None)
        for item in post["media"]:
            item.pop("asset", None)
    elif status == "unsure":
        need(post, "publishing")
    else:
        need(post, "draft", "approved")
        shutil.rmtree(media_folder(post["id"]), ignore_errors=True)
    post["status"] = status
    if status == "published":
        post.update(published=datetime.now().isoformat(timespec="seconds"), link=link)
    store(post)
    print(f"{post['id']} is now {status}")


def listing(posts):
    for p in posts:
        state = "expired" if p["status"] in ("draft", "approved") and expired(p) else p["status"]
        print(f"{p['id']}  {state}  {p['network']}  {p['language']}  {p['topic']}  {p.get('link', '')}".rstrip())
    if not posts:
        print("nothing")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    s = commands.add_parser("save")
    s.add_argument("file")
    s.add_argument("--topic", required=True)
    s.add_argument("--language", required=True, choices=["pt+en", "pt", "en"])
    s.add_argument("--project", default="")
    s.add_argument("--account", default="my profile")
    s.add_argument("--network", default="linkedin")
    s.add_argument("--route", default="manual")
    s.add_argument("--channel", default="")
    s.add_argument("--media", action="append", default=[])
    for name in ("show", "approve", "claim", "done", "unsure", "release", "drop"):
        c = commands.add_parser(name)
        c.add_argument("id")
        if name == "approve":
            c.add_argument("fingerprint")
        if name == "done":
            c.add_argument("--link", default="")
    u = commands.add_parser("upload")
    u.add_argument("id")
    u.add_argument("number", type=int)
    u.add_argument("--asset", required=True)
    u.add_argument("--url", required=True)
    commands.add_parser("recent")
    commands.add_parser("today")
    args = parser.parse_args(argv)
    try:
        with (data_dir() / ".lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if args.command == "save":
                save(args)
            elif args.command in ("recent", "today"):
                days = 30 if args.command == "recent" else 0
                first = (date.today() - timedelta(days=days)).isoformat()
                listing([p for p in all_posts() if p["created"][:10] >= first])
            else:
                post = load(args.id)
                if args.command == "show":
                    show(post)
                elif args.command == "approve":
                    approve(post, args.fingerprint)
                elif args.command == "claim":
                    claim(post)
                elif args.command == "upload":
                    upload(post, args)
                else:
                    finish(post, {"done": "published", "unsure": "unsure",
                                  "release": "draft", "drop": "dropped"}[args.command],
                           getattr(args, "link", ""))
    except (Refused, OSError, ValueError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
