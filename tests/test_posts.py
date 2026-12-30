"""All projects and posts are invented. Nothing here reaches the network."""
import contextlib
import io
import json
import os
import re
import stat
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from helpers import SCRIPTS, ScriptCase

sys.path.insert(0, str(SCRIPTS))
import posts  # noqa: E402

CHANNEL = "0123456789abcdef01234567"
ASSET = "89abcdef0123456789abcdef"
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

    def media(self, post_id):
        return json.loads((self.data / f"{post_id}.json").read_text())["media"]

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
        for change in ("text", "media"):
            post_id, print_ = self.save("--media", self.image())
            self.posts("approve", post_id, print_)
            if change == "text":
                self.edit(post_id, text="Other")
            else:
                Path(self.media(post_id)[0]["path"]).write_bytes(b"other")
            self.assertEqual(self.posts("claim", post_id).returncode, 1, change)

    def test_approved_file_is_a_private_copy(self):
        original = self.image()
        post_id, print_ = self.save("--media", original)
        self.image(shade=10)  # the same file name, with another picture
        self.assertEqual(self.posts("approve", post_id, print_).returncode, 0)
        copy = Path(self.media(post_id)[0]["path"])
        self.assertEqual(stat.S_IMODE(copy.stat().st_mode), 0o600)
        self.assertNotEqual(copy.read_bytes(), original.read_bytes())
        other, other_print = self.save("--media", original)
        self.assertNotEqual(print_, other_print)
        self.posts("drop", other)
        self.assertFalse((self.data / "media" / other).exists())

    def test_both_languages_in_one_post(self):
        text = "O lampião salvou. (English below)\n\nEnglish:\n\nThe lantern saved."
        result = self.posts("save", "-", "--topic", "t", "--language", "pt+en", text=text)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Language: pt+en", result.stdout)
        self.assertIn(text, result.stdout)
        result = self.posts("save", "-", "--topic", "t", "--language", "pt+en",
                            text="a" * 1500 + "\n\n" + "b" * 1500)
        self.assertIn("over the limit of 3000", result.stderr)

    def test_no_emojis(self):
        for text in ("Done \U0001F680", "Shipped \u2705", "I \u2764\ufe0f it", "Flag \U0001F1E7\U0001F1F7",
                     "Step 1\ufe0f\u20e3", "Star \u2b50", "Watch \u25b6 now"):
            result = self.posts("save", "-", "--topic", "t", "--language", "pt", text=text)
            self.assertIn("has an emoji", result.stderr, text)
        self.save(text="São 30 °C → 86 °F, “quase” 50% © 2026… ok :)")

    def test_emoji_added_after_saving(self):
        post_id, _ = self.save()
        self.edit(post_id, text="Done \U0001F680")
        print_ = re.search(r"Fingerprint: (\S+)", self.posts("show", post_id).stdout)[1]
        self.assertEqual(self.posts("approve", post_id, print_).returncode, 1)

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

    def upload(self, post_id, number=1, url="https://uploads.buffer.com/u/1", answer=ASSET):
        """Run the upload with a stand-in for the network."""
        sent = []

        def reply(request, timeout):
            self.assertTrue(request.get_header("User-agent", "").startswith("build-in-public/"))
            sent.append((request.get_method(), request.full_url, request.data.read()))
            return io.BytesIO(json.dumps({"id": answer, "status": "ready"}).encode())
        with (mock.patch.dict(os.environ, self.env), mock.patch("urllib.request.urlopen", reply),
              contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(out)):
            code = posts.main(["upload", post_id, str(number), "--asset", ASSET, "--url", url])
        return code, sent

    def test_files_are_uploaded_only_after_approval(self):
        shot = self.image()
        post_id, print_ = self.buffer("--media", shot)
        given = {"organizationId": "b" * 24, "file": {"name": "1-screen.png", "size": shot.stat().st_size}}
        upload = "mcp__x__upload_asset"
        self.assertEqual(self.gate(tool=upload, **given)[0], "deny")
        self.assertEqual(self.upload(post_id), (1, []))
        self.posts("approve", post_id, print_)
        self.assertEqual(json.loads(self.claim(post_id).stdout)["files"][0]["name"], "1-screen.png")
        self.assertEqual(self.gate(tool=upload, **given)[0], "ask")
        for wrong in ({**given, "file": {"name": "other.png", "size": 3}},
                      {**given, "url": "https://example.com/a.png"}, {"url": "https://example.com/a.png"}):
            self.assertEqual(self.gate(tool=upload, **wrong)[0], "deny")
        self.assertEqual(self.gate(tool="mcp__x__upload_client_file", **given)[0], "deny")

        right = {"channelId": CHANNEL, "schedulingType": "automatic", "mode": "shareNow", "text": TEXT}
        attached = [{"image": {"id": ASSET}}]
        self.assertEqual(self.gate(**right, assets=attached)[0], "deny")
        for bad in ({"url": "https://example.com/u"}, {"url": "https://uploads.buffer.com@example.com/u"},
                    {"url": "http://uploads.buffer.com/u"}, {"number": 2}):
            self.assertEqual(self.upload(post_id, **bad), (1, []))
        self.assertEqual(self.upload(post_id, answer="c" * 24)[0], 1)
        code, sent = self.upload(post_id)
        self.assertEqual((code, sent), (0, [("PUT", "https://uploads.buffer.com/u/1", shot.read_bytes())]))
        for assets in ([], [{"image": {"id": "d" * 24}}], attached * 2, [{"video": {"id": ASSET}}]):
            self.assertEqual(self.gate(**right, assets=assets)[0], "deny", assets)
        self.assertEqual(self.gate(**right, assets=attached)[0], "ask")

    def test_changed_copy_is_not_uploaded(self):
        post_id, print_ = self.buffer("--media", self.image())
        self.posts("approve", post_id, print_)
        self.claim(post_id)
        Path(self.media(post_id)[0]["path"]).write_bytes(b"other")
        self.assertEqual(self.upload(post_id), (1, []))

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
