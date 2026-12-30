#!/usr/bin/env python3
"""Hook that runs before a publishing tool while the skill is loaded.

It denies any post that isn't exactly the approved one, and makes Claude Code
ask the user about the one that is, in auto mode too. SKILL.md registers it
with "|| exit 2", so a crash also blocks the call.
"""
import json
import sys
from pathlib import Path

import platforms
import posts


def decide(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": decision,
        "permissionDecisionReason": reason}}))


def main():
    event = json.load(sys.stdin)
    tool, given = event["tool_name"], event.get("tool_input") or {}
    if tool == "Bash":
        # Lets "posts.py claim" confirm that this gate is running.
        if "posts.py" in given.get("command", "") and " claim " in given["command"]:
            (posts.data_dir() / "gate-live").touch()
        return
    if tool.endswith("__upload_client_file"):
        return decide("deny", "The file it sends can't be checked. Use upload_asset with "
                              "\"file\", then posts.py upload.")
    uploading = tool.endswith("__upload_asset")
    if not uploading and not tool.endswith("__create_post"):
        return decide("deny", "build-in-public only publishes new, approved posts. "
                              "The user can edit or delete posts in Buffer.")
    waiting = [p for p in posts.all_posts()
               if p["status"] == "publishing" and p["route"] == "buffer"]
    if len(waiting) != 1:
        return decide("deny", "No approved post is waiting. Get a yes, then run posts.py claim.")
    post = waiting[0]
    if post.get("asked"):
        return decide("deny", "This approval was already used. Check LinkedIn before trying again.")
    if posts.expired(post) or post["approved"] != posts.fingerprint(post):
        return decide("deny", "The approval expired or the post changed. Ask again.")
    posts.verify(post)
    handoff = platforms.handoff(post)
    if uploading:
        files = [{"name": f["name"], "size": f["size"]} for f in handoff.get("files", [])]
        if given.keys() - {"organizationId", "file"} or given.get("file") not in files:
            return decide("deny", "Only the files of the approved post can be uploaded.")
        path = next(m["path"] for m in post["media"] if Path(m["path"]).name == given["file"]["name"])
        return decide("ask", f"Send this file to Buffer, for the approved post?\n{path}")
    if "arguments" not in handoff:
        return decide("deny", "The approved files haven't been uploaded yet.")
    expected = handoff["arguments"]
    if not expected.get("assets") and given.get("assets") == []:
        given = {k: v for k, v in given.items() if k != "assets"}
    if given != expected:
        wrong = sorted(k for k in given.keys() | expected.keys() if given.get(k) != expected.get(k))
        return decide("deny", f"Not the approved post. Different: {', '.join(wrong)}")
    post["asked"] = True
    posts.store(post)
    media = "".join(f"\nMedia: {m['path']}" for m in post["media"])
    decide("ask", f"Publish this now on LinkedIn ({post['account']})?{media}\n\n{post['text']}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:  # anything unexpected must block, not let through
        print(f"publishing gate failed: {error}", file=sys.stderr)
        sys.exit(2)
