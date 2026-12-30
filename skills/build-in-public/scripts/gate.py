#!/usr/bin/env python3
"""Hook that runs before a publishing tool while the skill is loaded.

It denies any post that isn't exactly the approved one, and makes Claude Code
ask the user about the one that is, in auto mode too. SKILL.md registers it
with "|| exit 2", so a crash also blocks the call.
"""
import json
import sys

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
    if not tool.endswith("__create_post"):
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
    expected = platforms.handoff(post)["arguments"]
    assets = given.get("assets") or []
    rest = {k: v for k, v in given.items() if k != "assets"}
    if rest != expected:
        wrong = sorted(k for k in rest.keys() | expected.keys() if rest.get(k) != expected.get(k))
        return decide("deny", f"Not the approved post. Different: {', '.join(wrong)}")
    if len(assets) != len(post["media"]):
        return decide("deny", "The number of attached files isn't the approved one.")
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
