"""Every post here is invented. The CSV headers follow LinkedIn's export as
described by third parties, because no real export was available."""
import csv
import io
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

    def test_stored_privately_and_apart_from_drafts(self):
        self.history("add", "-", text=OLD)
        file = self.data / "history/posts.json"
        self.assertEqual(stat.S_IMODE(file.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(file.parent.stat().st_mode), 0o700)
        self.assertEqual(self.script("posts.py", "recent").stdout.strip(), "nothing")


if __name__ == "__main__":
    unittest.main()
