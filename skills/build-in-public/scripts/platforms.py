"""Networks a post can be written for, and the ways it can be sent.

To add a network: write its rules file, add it to NETWORKS, and add the routes
that support it. Each network needs its own approval.
"""
import re

NETWORKS = {
    "linkedin": {"name": "LinkedIn", "limit": 3000, "rules": "references/writing-rules.md"},
}

ROUTES = {
    "manual": {"networks": ["linkedin"]},
    "buffer": {"networks": ["linkedin"]},
}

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
        return {"action": "the user pastes this text", "text": post["text"]}
    return {
        "action": "call Buffer's create_post with exactly these arguments",
        "arguments": {"channelId": post["channel"], "schedulingType": "automatic",
                      "mode": "shareNow", "text": post["text"]},
        "attach": [m["path"] for m in post["media"]],
    }
