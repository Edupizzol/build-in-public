"""All projects are invented."""
import unittest

from helpers import ScriptCase


class Staged(ScriptCase):
    def run_check(self, text, file="a.md"):
        folder = self.repo("site")
        (folder / file).write_text(text)
        self.git(folder, "add", file)
        return self.script("check_staged.py", cwd=folder)

    def test_blocks_without_printing_the_name(self):
        self.config.write_text('[[project]]\nname = "Secret Owl"\n[[project]]\nname = "Weather CLI"\nvisibility = "public"')
        for text in ("one\nsecret_owl", "one\nweather-cli"):
            result = self.run_check(text)
            self.assertEqual(result.returncode, 1)
            self.assertIn("a.md:2", result.stderr)
            self.assertNotRegex(result.stderr.lower(), "owl|weather")
        self.assertEqual(self.run_check("clean").returncode, 0)

    def test_file_name(self):
        self.config.write_text('[[project]]\nname = "Secret Owl"')
        self.assertEqual(self.run_check("x", "secret-owl.md").returncode, 1)

    def test_own_repo_name_is_fine(self):
        self.config.write_text(f'[[project]]\npath = "{self.root}/site"\nvisibility = "public"')
        self.assertEqual(self.run_check("this site").returncode, 0)

    def test_broken_config_blocks(self):
        self.config.write_text("[[project")
        self.assertEqual(self.run_check("clean").returncode, 1)


if __name__ == "__main__":
    unittest.main()
