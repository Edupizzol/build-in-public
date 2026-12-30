"""All projects and posts are invented. Nothing here reaches the network."""
import json
import re
import unittest
from datetime import datetime, timedelta

from helpers import ScriptCase

CHANNEL = "0123456789abcdef01234567"
TEXT = "The lantern saved before the level loaded.\nOne line moved."


class Posts(ScriptCase):
    def posts(self, *args, text=""):
        return self.script("posts.py", *args, text=text)

    def save(self, *extra, text=TEXT):
        result = self.posts("save", "-", "--topic", "saving", "--language", "en", *extra, text=text)
        self.assertEqual(result.returncode, 0, result.stderr)
        return (re.search(r"ID: (\S+)", result.stdout)[1],
                re.search(r"Fingerprint: (\S+)", result.stdout)[1])

    def buffer(self, *extra):
        return self.save("--route", "buffer", "--channel", CHANNEL, *extra)

    def edit(self, post_id, **changes):
        path = self.data / f"{post_id}.json"
        path.write_text(json.dumps({**json.loads(path.read_text()), **changes}))

    def gate(self, tool="mcp__x__create_post", raw=None, **given):
        event = raw if raw is not None else json.dumps({"tool_name": tool, "tool_input": given})
        result = self.script("gate.py", text=event)
        if not result.stdout:
            return result.returncode, ""
        output = json.loads(result.stdout)["hookSpecificOutput"]
        return output["permissionDecision"], output["permissionDecisionReason"]

    def claim(self, post_id):
        self.gate(tool="Bash", command=f"python3 posts.py claim {post_id}")
        return self.posts("claim", post_id)

    def claimed(self, *extra):
        post_id, print_ = self.buffer(*extra)
        self.posts("approve", post_id, print_)
        result = self.claim(post_id)
        self.assertEqual(result.returncode, 0, result.stderr)
        return post_id, json.loads(result.stdout)["arguments"]

    def test_manual_flow(self):
        post_id, print_ = self.save()
        self.assertEqual(self.posts("approve", post_id, print_).returncode, 0)
        self.assertIn("One line moved", self.posts("claim", post_id).stdout)
        self.assertEqual(self.posts("done", post_id, "--link", "https://example.com/1").returncode, 0)
        self.assertIn("published", self.posts("recent").stdout)

    def test_user_pasted_a_draft(self):
        post_id, _ = self.save()
        self.assertEqual(self.posts("done", post_id).returncode, 0)
        post_id, _ = self.buffer()
        self.assertEqual(self.posts("done", post_id).returncode, 1)

    def test_files_are_private(self):
        post_id, _ = self.save()
        self.assertEqual((self.data / f"{post_id}.json").stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.data.stat().st_mode & 0o777, 0o700)

    def test_no_approval_no_claim(self):
        post_id, _ = self.save()
        self.assertEqual(self.posts("claim", post_id).returncode, 1)
        self.assertEqual(self.posts("approve", post_id, "0" * 16).returncode, 1)

    def test_approval_works_once(self):
        post_id, print_ = self.save()
        self.posts("approve", post_id, print_)
        self.assertEqual(self.posts("claim", post_id).returncode, 0)
        self.assertEqual(self.posts("claim", post_id).returncode, 1)

    def test_change_after_approval(self):
        clip = self.root / "clip.mp4"
        for change in ("text", "media"):
            clip.write_text("one")
            post_id, print_ = self.save("--media", clip)
            self.posts("approve", post_id, print_)
            self.edit(post_id, text="Other") if change == "text" else clip.write_text("two")
            self.assertEqual(self.posts("claim", post_id).returncode, 1, change)

    def test_expiry(self):
        for days, code in ((1, 0), (2, 1)):
            post_id, print_ = self.save()
            self.edit(post_id, created=(datetime.now() - timedelta(days=days)).isoformat())
            self.assertEqual(self.posts("approve", post_id, print_).returncode, code)

    def test_project_made_private_after_approval(self):
        post_id, print_ = self.save("--project", "Lantern")
        self.posts("approve", post_id, print_)
        self.config.write_text('[[project]]\nname = "Lantern"')
        self.assertEqual(self.posts("claim", post_id).returncode, 1)

    def test_bad_posts_refused(self):
        self.config.write_text('[[project]]\nname = "Secret Owl"')
        for text, extra in [("about secret-owl", []), ("x" * 3001, []), ("", []), ("**bold**", []),
                            ("fine", ["--network", "other"]), ("fine", ["--route", "buffer"]),
                            ("fine", ["--project", "secret owl"]), ("fine", ["--media", "missing.png"])]:
            result = self.posts("save", "-", "--topic", "t", "--language", "en", *extra, text=text)
            self.assertEqual(result.returncode, 1, (text[:20], extra))
        self.save(text="x" * 3000)

    def test_unsure_is_not_retried(self):
        post_id, _ = self.claimed()
        self.posts("unsure", post_id)
        self.assertEqual(self.claim(post_id).returncode, 1)
        self.posts("release", post_id)
        self.assertEqual(self.claim(post_id).returncode, 1)

    def test_buffer_claim_needs_the_gate(self):
        post_id, print_ = self.buffer()
        self.posts("approve", post_id, print_)
        self.assertIn("gate isn't active", self.posts("claim", post_id).stderr)

    def test_gate_asks_once_for_the_exact_post(self):
        _, arguments = self.claimed()
        decision, reason = self.gate(**arguments)
        self.assertEqual(decision, "ask")
        self.assertIn(TEXT, reason)
        self.assertEqual(self.gate(**arguments)[0], "deny")

    def test_gate_denies_anything_else(self):
        _, right = self.claimed()
        for change in ({"text": TEXT + " "}, {"channelId": "f" * 24}, {"mode": "addToQueue"},
                       {"assets": [{"image": {"id": "1"}}]}, {"dueAt": "2030-01-01T00:00:00Z"},
                       {"metadata": {"linkedin": {"firstComment": "hi"}}}):
            self.assertEqual(self.gate(**{**right, **change})[0], "deny", change)
        self.assertEqual(self.gate(tool="mcp__x__edit_post", postId="1")[0], "deny")
        self.assertEqual(self.gate(**right)[0], "ask")

    def test_gate_checks_media_count(self):
        clip = self.root / "clip.png"
        clip.write_text("one")
        _, right = self.claimed("--media", clip)
        self.assertEqual(self.gate(**right)[0], "deny")
        self.assertEqual(self.gate(**right, assets=[{"image": {"id": "1"}}])[0], "ask")

    def test_gate_without_approval_or_with_bad_input(self):
        self.assertEqual(self.gate(text=TEXT)[0], "deny")
        self.assertEqual(self.gate(raw="not json")[0], 2)
        self.claimed()
        self.config.write_text("[[project")
        self.assertEqual(self.gate(text=TEXT)[0], 2)

    def test_gate_leaves_other_commands_alone(self):
        self.assertEqual(self.gate(tool="Bash", command="ls"), (0, ""))
        self.assertFalse((self.data / "gate-live").exists())


if __name__ == "__main__":
    unittest.main()
