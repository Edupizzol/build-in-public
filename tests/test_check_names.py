"""Run with: python3 -m unittest discover tests. All projects are invented."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "skills/build-in-public/scripts/check_names.py"
CONFIG = """
[[project]]
name = "Weather CLI"
visibility = "public"
never_mention = ["Acme Forecasts"]

[[project]]
path = "~/code/padaria-são-joão"
visibility = "private"
aliases = ["Pão Quente", "PSJ"]

[[project]]
name = "Moon Garden"
"""


class CheckNames(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.config = Path(folder.name) / "projects.toml"
        self.config.write_text(CONFIG)

    def run_script(self, *args, text=""):
        env = {**os.environ, "BUILD_IN_PUBLIC_CONFIG": str(self.config)}
        return subprocess.run([sys.executable, SCRIPT, *args], input=text,
                              capture_output=True, text=True, env=env)

    def check(self, text):
        return self.run_script("check", "-", text=text).returncode

    def test_status(self):
        for name, expected in [("weather-cli", "public"), ("psj", "private"),
                               ("Moon Garden", "private"), ("Other", "unlisted")]:
            self.assertEqual(self.run_script("status", name).stdout.strip(), expected)

    def test_public_project_passes(self):
        self.assertEqual(self.check("Shipped Weather CLI today."), 0)

    def test_private_names_blocked_in_any_spelling(self):
        for text in ["padaria-sao-joao", "PADARIA SÃO JOÃO", "Padaria_Sao_Joao",
                     "#PaoQuenteLaunch", "the PSJ app", "Moon-Garden", "moon\ngarden"]:
            self.assertEqual(self.check(text), 1, text)

    def test_never_mention_applies_to_public_projects(self):
        self.assertEqual(self.check("Data from acme forecasts"), 1)

    def test_short_name_needs_whole_word(self):
        self.assertEqual(self.check("The upsjump test"), 0)

    def test_reports_line(self):
        result = self.run_script("check", "-", text="fine\nPão Quente")
        self.assertIn("line 2", result.stdout)

    def test_missing_config_says_nothing_was_checked(self):
        self.config.unlink()
        self.assertEqual(self.run_script("status", "Weather CLI").stdout.strip(), "unlisted")
        self.assertIn("no names were checked", self.run_script("check", "-", text="x").stdout)

    def test_unlisted_project_folder_warns(self):
        roots = self.config.parent / "code"
        for name in ("harbor-map", "Weather CLI"):
            (roots / name).mkdir(parents=True)
        self.config.write_text(f'project_roots = ["{roots}"]\n' + CONFIG)
        result = self.run_script("check", "-", text="Harbor Map and Weather CLI")
        self.assertEqual(result.returncode, 0)
        self.assertIn("harbor-map is a project folder", result.stdout)
        self.assertNotIn("Weather CLI is", result.stdout)

    def test_broken_config_is_an_error_not_a_pass(self):
        for bad in ["[[project", '[[project]]\nvisibility = "private"',
                    '[[project]]\nname = "X"\naliases = "Y"']:
            self.config.write_text(bad)
            self.assertEqual(self.check("anything"), 2, bad)


if __name__ == "__main__":
    unittest.main()
