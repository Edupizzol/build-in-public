"""Every post here is invented. The CSV headers follow LinkedIn's export as
described by third parties, because no real export was available."""
import csv
import io
import json
import stat
import unittest
import zipfile

from helpers import ScriptCase

HEADERS = ["Date", "ShareLink", "ShareCommentary", "SharedUrl", "MediaUrl", "Visibility"]
LINK = "https://www.linkedin.com/feed/update/urn:li:share:1"
OLD = 'We built Paper Lantern in 48 hours.\n\nIt said "hello", then crashed, twice.'


def shares(*rows, headers=HEADERS, before=""):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(headers)
    writer.writerows(rows)
    return before + out.getvalue()


def row(text, link=LINK, day="2026-03-01 12:00:00"):
    return [day, link, text, "", "", "MEMBER_NETWORK"]


class History(ScriptCase):
    def setUp(self):
        super().setUp()
        self.config.write_text('[[project]]\nname = "Paper Lantern"\naliases = ["Glow Jam"]\n'
                               'visibility = "public"\n'
                               '[[project]]\nname = "Tin Robot"\nvisibility = "public"\n'
                               '[[project]]\nname = "Quiet Harbor"\nvisibility = "private"\n')

    def history(self, *args, text="", code=0):
        result = self.script("history.py", *args, text=text)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def export(self, content, name="Shares.csv"):
        path = self.root / name
        path.write_text(content)
        return path

    def test_import_keeps_whole_text_and_finds_it(self):
        self.history("import", self.export(shares(row(OLD))))
        found = self.history("find", "paper lantern")
        self.assertIn("1 earlier post", found)
        self.assertIn('It said "hello", then crashed, twice.', found)
        self.assertIn(LINK, found)

    def test_import_twice_adds_nothing(self):
        path = self.export(shares(row(OLD), row("Another", LINK + "2")))
        self.assertIn("2 of them new", self.history("import", path))
        self.assertIn("0 of them new", self.history("import", path))

    def test_zip_reads_only_the_posts(self):
        path = self.root / "export.zip"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("Complete/Shares_123.csv", shares(row(OLD)))
            z.writestr("messages.csv", shares(row("a private message", LINK + "9")))
        self.assertIn("read 1 posts", self.history("import", path))
        self.assertNotIn("private message", self.history("list"))

    def test_folder(self):
        (self.root / "export").mkdir()
        self.export(shares(row(OLD)), "export/shares.csv")
        self.assertIn("read 1 posts", self.history("import", self.root / "export"))

    def test_changed_headers_and_notes_before_them(self):
        content = shares(["2026-03-01", OLD], headers=["Post Date", "Post Text"],
                         before="Notes:\nsomething\n\n")
        self.history("import", self.export(content))
        self.assertIn("1 earlier post", self.history("find", "Paper Lantern"))

    def test_unknown_format_says_so(self):
        out = self.history("import", self.export("a,b\n1,2\n"), code=1)
        self.assertIn("a, b", out)
        self.assertIn("not imported", self.history("list"))

    def test_zip_without_posts(self):
        path = self.root / "export.zip"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("Profile.csv", "x")
        self.assertIn("no Shares CSV", self.history("import", path, code=1))

    def test_posts_without_text_are_counted(self):
        self.assertIn("1 had no text", self.history("import", self.export(shares(row(OLD), row("")))))

    def test_alias_finds_the_project(self):
        self.history("add", "-", text="Second place at glow-jam!")
        self.assertIn("Paper Lantern: 1 earlier", self.history("find", "Paper Lantern"))

    def test_no_term_covers_public_projects_only(self):
        self.history("add", "-", text=OLD)
        out = self.history("find")
        self.assertIn("Paper Lantern: 1 earlier", out)
        self.assertIn("Tin Robot: 0 earlier", out)
        self.assertNotIn("Quiet Harbor", out)

    def test_says_when_history_is_missing(self):
        self.assertIn("ask the user", self.history("find", "Tin Robot"))
        self.history("add", "-", text="One old post")
        self.assertIn("ask the user", self.history("find", "Tin Robot"))
        self.history("import", self.export(shares(row(OLD))))
        self.assertNotIn("ask the user", self.history("find", "Tin Robot"))

    def test_link_alone_is_refused(self):
        self.assertIn("a link alone", self.history("add", "-", "--link", LINK, code=1))

    def test_export_replaces_a_note_with_the_same_link(self):
        self.history("add", "-", "--link", LINK + "/?utm_source=share", text="About Paper Lantern")
        self.history("import", self.export(shares(row(OLD))))
        self.assertIn("1 earlier post", self.history("find", "Paper Lantern"))

    def test_own_posts_count_only_once_published(self):
        saved = self.script("posts.py", "save", "-", "--topic", "saving", "--language", "en",
                            "--project", "Tin Robot", text="It walks now.")
        self.assertIn("Tin Robot: 0 earlier", self.history("find", "Tin Robot"))
        self.script("posts.py", "done", saved.stdout.split()[1])
        self.assertIn("Tin Robot: 1 earlier", self.history("find", "Tin Robot"))
        self.history("import", self.export(shares(row("It walks now."))))
        self.assertIn("Tin Robot: 1 earlier", self.history("find", "Tin Robot"))

    def test_saving_a_draft_warns_about_earlier_posts(self):
        self.history("import", self.export(shares(row(OLD))))
        save = ("save", "-", "--topic", "t", "--language", "en", "--project")
        self.assertIn("already posted", self.script("posts.py", *save, "Glow Jam", text="New").stdout)
        self.assertNotIn("already posted", self.script("posts.py", *save, "Tin Robot", text="N").stdout)

    def page(self, *items, name="page.json", wrap=False):
        content = {"posts": list(items), "pageInfo": {"hasNextPage": False}}
        if wrap:
            content = [{"type": "text", "text": json.dumps(content)}]
        path = self.root / name
        path.write_text(json.dumps(content))
        return path

    def sent(self, text, **more):
        return {"id": "0" * 24, "status": "sent", "via": "network", "text": text,
                "channelService": "linkedin", "sentAt": "2026-03-01T12:00:00Z",
                "createdAt": "2026-12-30T00:00:00Z", **more}

    def test_buffer_pages_and_repeats(self):
        pages = [self.page(self.sent(OLD), name="1.json"),
                 self.page(self.sent("The robot walks"), name="2.json", wrap=True)]
        self.assertIn("2 of them new", self.history("import-buffer", *pages))
        self.assertIn("0 of them new", self.history("import-buffer", *pages))
        found = self.history("find", "Paper Lantern")
        self.assertIn("1 earlier post", found)
        self.assertIn("- 2026-03-01 (Buffer, posted elsewhere)", found)

    def test_asks_only_when_nothing_could_be_checked(self):
        self.history("import-buffer", self.page())
        self.assertIn("ask the user", self.history("find", "Tin Robot"))
        self.history("import-buffer", self.page(self.sent(OLD)))
        for command in (("find", "Tin Robot"), ("list",)):
            out = self.history(*command)
            self.assertIn("without asking", out)
            self.assertNotIn("ask the user", out)
        path = self.data / "history/posts.json"
        path.write_text(json.dumps({**json.loads(path.read_text()), "buffer": "2026-01-01"}))
        self.assertIn("ask the user", self.history("find", "Tin Robot"))

    def test_buffer_ignores_unsent_and_other_networks(self):
        out = self.history("import-buffer", self.page(
            self.sent("a draft", status="draft"), self.sent("later", status="scheduled"),
            self.sent("elsewhere", channelService="mastodon"), self.sent("")))
        self.assertIn("read 0 posts", out)

    def test_buffer_empty_and_unrecognized(self):
        self.assertIn("read 0 posts", self.history("import-buffer", self.page()))
        bad = self.root / "bad.json"
        bad.write_text('{"error": "signed out"}')
        self.assertIn("no posts recognized", self.history("import-buffer", bad, code=1))

    def test_same_post_in_buffer_and_export(self):
        long = "Paper Lantern " + "burned down while we were still walking home. " * 6
        pages = self.page(self.sent(long + "https://example.com/a", externalLink=LINK + "77"),
                          self.sent(long[:200] + "and then a different ending"))
        file = self.export(shares(row(long + "https://lnkd.in/x #gamedev")))
        for order in (("import-buffer", pages), ("import", file)), (("import", file), ("import-buffer", pages)):
            for path in self.data.glob("history/*"):
                path.unlink()
            for step in order:
                self.history(*step)
            found = self.history("find", "Paper Lantern")
            self.assertIn("2 earlier posts", found)
            self.assertIn("#gamedev", found)

    def test_voice_uses_only_what_the_user_wrote(self):
        mine, drafted = "I like slow games. " * 15, "This one came from the skill. " * 10
        self.history("import-buffer", self.page(
            self.sent(mine), self.sent(drafted), self.sent("Too short"),
            self.sent("Scheduled in Buffer. " * 15, via="buffer")))
        self.history("add", "-", text="A note about an old post. " * 10)
        saved = self.script("posts.py", "save", "-", "--topic", "t", "--language", "en", text=drafted)
        self.script("posts.py", "done", saved.stdout.split()[1])
        out = self.history("voice")
        self.assertIn("I like slow games", out)
        for other in ("from the skill", "Too short", "Scheduled", "A note"):
            self.assertNotIn(other, out)
        self.config.write_text("voice_sample = false\n" + self.config.read_text())
        self.assertNotIn("slow games", self.history("voice"))

    def test_stored_privately_and_apart_from_drafts(self):
        self.history("add", "-", text=OLD)
        file = self.data / "history/posts.json"
        self.assertEqual(stat.S_IMODE(file.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(file.parent.stat().st_mode), 0o700)
        self.assertEqual(self.script("posts.py", "recent").stdout.strip(), "nothing")


if __name__ == "__main__":
    unittest.main()
