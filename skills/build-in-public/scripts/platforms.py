"""Networks a post can be written for, and the ways it can be sent.

To add a network: write its rules file, add it to NETWORKS, and add the routes
that support it. Each network needs its own approval.
"""
from pathlib import Path
import re

NETWORKS = {
    "linkedin": {"name": "LinkedIn", "limit": 3000, "rules": "references/writing-rules.md"},
}

ROUTES = {
    "manual": {"networks": ["linkedin"]},
    "buffer": {"networks": ["linkedin"]},
}

# Emojis, and symbols that are often shown as one. Plain arrows, (c) and (tm) are fine.
EMOJI = re.compile("[\U0001F000-\U0001FAFF\U000E0020-\U000E007F\u2600-\u27BF\u2B00-\u2BFF"
                   "\u231A\u231B\u2328\u23CF\u23E9-\u23FA\u24C2\u25AA\u25AB\u25B6\u25C0\u25FB-\u25FE"
                   "\u203C\u2049\u3030\u303D\u3297\u3299\uFE0F\u20E3]")

MARKDOWN = [
    (r"\*\*[^*\n]+\*\*|__[^_\n]+__", "bold marks"),
    (r"(?m)^#{1,6} ", "a heading"),
    (r"\[[^\]\n]+\]\(https?://", "a Markdown link"),
    (r"```", "a code block"),
]


def check(post):
    """Return the reasons this post can't go out as it is."""
    network, route = NETWORKS.get(post["network"]), ROUTES.get(post["route"])
    if not network:
        return [f"unknown network {post['network']!r}: no writing rules for it yet"]
    if not route or post["network"] not in route["networks"]:
        return [f"{post['route']!r} can't send to {network['name']}"]
    problems = []
    if not post["text"].strip():
        problems.append("the text is empty")
    if found := EMOJI.search(post["text"]):
        line = post["text"].count("\n", 0, found.start()) + 1
        problems.append(f"line {line} has an emoji, and posts never use them")
    # LinkedIn doesn't say how it counts, so use the stricter count, where an
    # emoji is two.
    length = len(post["text"].encode("utf-16-le")) // 2
    if length > network["limit"]:
        problems.append(f"{length} characters, over the limit of {network['limit']}")
    problems += [f"contains {what}, which {network['name']} shows as plain symbols"
                 for pattern, what in MARKDOWN if re.search(pattern, post["text"])]
    if post["route"] == "buffer" and not re.fullmatch(r"[0-9a-f]{24}", post["channel"]):
        problems.append("Buffer needs the 24-character channel ID from list_channels")
    return problems


def preview(post):
    lines = [f"Network: {NETWORKS[post['network']]['name']}", f"Sent by: {post['route']}",
             f"Account: {post['account']}", f"Language: {post['language']}"]
    lines += [f"Media: {m['path']}" for m in post["media"]] or ["Media: none"]
    return "\n".join(lines) + "\n\n" + post["text"]


def handoff(post):
    """What to do with an approved post. Scripts here never publish."""
    if post["route"] == "manual":
        return {"action": "the user pastes this text and attaches the files",
                "text": post["text"], "files": [m["path"] for m in post["media"]]}
    missing = [{"number": n, "name": Path(m["path"]).name, "size": Path(m["path"]).stat().st_size}
               for n, m in enumerate(post["media"], 1) if not m.get("asset")]
    if missing:
        return {"action": "upload these files first, as references/publishing.md says",
                "files": missing}
    arguments = {"channelId": post["channel"], "schedulingType": "automatic",
                 "mode": "shareNow", "text": post["text"]}
    if post["media"]:
        arguments["assets"] = [{"video" if m["kind"] == "video" else "image": {"id": m["asset"]}}
                               for m in post["media"]]
    return {"action": "call Buffer's create_post with exactly these arguments",
            "arguments": arguments}
