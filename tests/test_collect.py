"""All projects are invented."""
import unittest

from helpers import ScriptCase


class Collect(ScriptCase):
    def write(self, *projects):
        self.config.write_text("\n".join(
            "[[project]]\n" + "\n".join(f"{k} = {v!r}" for k, v in p.items()) for p in projects))

    def test_no_public_project_asks_for_a_topic(self):
        self.assertEqual(self.script("collect.py").returncode, 3)
        self.write({"path": str(self.repo("secret-owl"))})
        result = self.script("collect.py")
        self.assertEqual(result.returncode, 3)
        self.assertNotIn("owl", result.stdout)

    def test_reads_public_and_never_private(self):
        public, private = self.repo("weather-cli"), self.repo("secret-owl")
        self.commit(public, "Add hourly view", "README.md")
        self.git(public, "tag", "v1.0")
        self.commit(public, "Copy parser from Secret Owl")
        self.commit(private, "Owl login screen")
        self.write({"path": str(public), "visibility": "public"},
                   {"path": str(private), "visibility": "private"})
        out = self.script("collect.py").stdout
        for expected in ["Add hourly view", "doc changed: README.md", "v1.0", "1 lines left out"]:
            self.assertIn(expected, out)
        self.assertNotIn("wl", out)

    def test_only_own_commits(self):
        folder = self.repo("weather-cli")
        self.commit(folder, "Mine")
        self.commit(folder, "Theirs", author="Sam Other <sam@example.com>")
        self.write({"path": str(folder), "visibility": "public"})
        out = self.script("collect.py").stdout
        self.assertIn("Mine", out)
        self.assertNotIn("Theirs", out)

    def test_folder_inside_a_bigger_repo_is_skipped(self):
        home = self.repo("home")
        self.commit(home, "Everything in the home folder")
        (home / "game").mkdir()
        self.write({"path": str(home / "game"), "visibility": "public"})
        out = self.script("collect.py").stdout
        self.assertIn("skipped: not the root", out)
        self.assertNotIn("Everything", out)

    def test_overlap_with_private_is_skipped(self):
        outer = self.repo("outer")
        self.commit(outer, "Outer work")
        inner = self.repo("outer/inner")
        self.write({"path": str(outer), "visibility": "public"}, {"path": str(inner)})
        out = self.script("collect.py").stdout
        self.assertIn("overlaps", out)
        self.assertNotIn("Outer work", out)

    def test_broken_config(self):
        self.config.write_text("[[project")
        self.assertEqual(self.script("collect.py").returncode, 2)

    def test_one_project(self):
        folder = self.repo("lantern")
        self.commit(folder, "Mine")
        self.commit(folder, "Theirs", author="Kim Example <kim@example.com>")
        self.config.write_text(f'[[project]]\nname = "Paper Lantern"\npath = "{folder}"\nvisibility = "public"\n'
                               '[[project]]\nname = "Tin Robot"\nvisibility = "public"\n'
                               f'[[project]]\nname = "Quiet Harbor"\npath = "{self.root / "harbor"}"\n')
        out = self.script("collect.py", "--project", "paper-lantern").stdout
        self.assertIn(f"folder: {folder}", out)
        self.assertIn("made 1 of 2 commits", out)
        self.assertNotIn("Theirs", out)
        for name in ("Quiet Harbor", "Unknown", "Tin Robot"):
            result = self.script("collect.py", "--project", name)
            self.assertEqual(result.returncode, 3)
            self.assertNotIn("folder:", result.stdout)


if __name__ == "__main__":
    unittest.main()
