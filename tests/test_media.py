"""Everything shown here is invented. The capture tests need Chromium and Node."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from helpers import SCRIPTS, ScriptCase

PAGE = """<!doctype html><title>Paper Lantern</title>
<style>body{font:32px sans-serif;background:#123;color:#fff}#bar{height:80px;background:orange;width:90%}
.run #bar{width:5%;transition:width 3s linear} #far{margin-top:3000px}</style>
<h1>Paper Lantern</h1><div id=bar></div><input id=name><p id=state>unlit</p>
<button onclick="document.body.className='run';state.textContent='burning for '+document.querySelector('#name').value">Light it</button>
<p id=far>far below</p><p hidden>never shown</p>"""


def free_memory():
    try:
        line = next(x for x in Path("/proc/meminfo").read_text().splitlines() if "MemAvailable" in x)
        return int(line.split()[1]) // 1024
    except (OSError, StopIteration):
        return 10_000


def has(*programs):
    return all(map(shutil.which, programs))


class Check(ScriptCase):
    def check(self, *files):
        result = self.script("media.py", "check", *files)
        return result.returncode, result.stdout + result.stderr

    def test_clean_image(self):
        self.assertEqual(self.check(self.image(shows="Leaks found: 3"))[0], 0)

    def test_blocks_private_names_and_keys(self):
        self.config.write_text('[[project]]\nname = "Quiet Harbor"')
        for text in ("from quiet-harbor", "api_key = 9f8e7d6c5b4a", "ghp_" + "a1" * 15, "senha: hunter2hunter2",
                     "api key = tm 9f8e7d6c5b4a3210"):
            self.assertEqual(self.check(self.image(shows=text))[0], 1, text)
        self.assertEqual(self.check(self.image(shows="Token: required. Password: minimum length 8"))[0], 0)
        self.assertEqual(self.check(self.image("quiet_harbor.png"))[0], 1)

    def test_notes_personal_details(self):
        code, out = self.check(self.image(shows="robin@example.com 123.456.789-00 /home/robin"))
        self.assertEqual(code, 0)
        for what in ("email", "CPF", "a path"):
            self.assertIn(what, out)

    def test_saved_text_of_another_picture_is_ignored(self):
        self.image(shows="api_key = 9f8e7d6c5b4a")
        self.assertEqual(self.check(self.image(shade=9))[0], 0)

    def test_bad_files(self):
        fake, document = self.root / "fake.png", self.root / "a.pdf"
        fake.write_text("not a picture")
        document.write_text("x")
        big = self.image("big.png")
        big.write_bytes(big.read_bytes() + b"0" * 11 * 1024 * 1024)
        for path in (fake, document, big, self.root / "missing.png"):
            self.assertEqual(self.check(path)[0], 1, path)

    def test_saving_a_post_checks_its_files(self):
        save = ("posts.py", "save", "-", "--topic", "t", "--language", "en", "--media")
        result = self.script(*save, self.image(shows="token=abcdef123456"), text="Fine")
        self.assertIn("key, token", result.stderr)
        self.assertEqual(list(self.data.glob("*.json")), [])

    @unittest.skipUnless(has("magick", "tesseract"), "needs ImageMagick and tesseract")
    def test_reads_text_inside_the_picture(self):
        self.config.write_text('[[project]]\nname = "Quiet Harbor"')
        path = self.root / "photo.png"
        subprocess.run(["magick", "-size", "900x200", "xc:white", "-pointsize", "60", "-annotate", "+40+120",
                        "Quiet Harbor build", path], check=True)
        self.assertEqual(self.check(path)[0], 1)

    @unittest.skipUnless(has("ffmpeg", "ffprobe"), "needs ffmpeg")
    def test_clips(self):
        def clip(name, seconds, source="testsrc=s=640x360"):
            path = self.root / name
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", source, "-t", str(seconds),
                            "-pix_fmt", "yuv420p", path], check=True)
            return path
        good = clip("good.mp4", 4, "testsrc2=s=640x360")
        self.assertEqual(self.check(good), (0, self.check(good)[1]))
        self.assertIn("seconds; it must be", self.check(clip("short.mp4", 1))[1])
        self.assertIn("too small", self.check(clip("still.mp4", 4, "color=blue:s=320x180"))[1])
        self.assertIn("one clip", self.check(good, self.image())[1])
        self.script("media.py", "sheet", good, self.root / "sheet.png")
        self.assertTrue((self.root / "sheet.png").exists())


@unittest.skipUnless(has("chromium", "node", "ffmpeg", "ffprobe"), "needs Chromium, Node and ffmpeg")
@unittest.skipIf(free_memory() < 700, "not enough free memory for Chromium")
class Capture(ScriptCase):
    def capture(self, *args, steps=None):
        page = self.root / "page.html"
        page.write_text(PAGE)
        if steps is not None:
            (self.root / "steps.json").write_text(json.dumps(steps))
            args = (*args, "--steps", self.root / "steps.json")
        return subprocess.run(["node", SCRIPTS / "capture.mjs", page.as_uri(), "--out", self.root / "out",
                               *map(str, args)], capture_output=True, text=True, env=self.env)

    def test_screenshots_and_clip(self):
        result = self.capture("--video", "clip", steps=[
            {"shot": "before"}, {"type": ["#name", "Robin"]}, {"clickText": "Light it"}, {"wait": 3500}, {"shot": "after"}])
        self.assertEqual(result.returncode, 0, result.stderr)
        text = json.loads((self.root / "out/after.png.json").read_text())["text"]
        self.assertIn("burning for Robin", text)
        for hidden in ("far below", "never shown"):
            self.assertNotIn(hidden, text)
        out = self.script("media.py", "check", self.root / "out/after.png").stdout
        self.assertIn("nothing blocking", out)
        details = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,pix_fmt:format=duration",
                                  "-of", "default=nw=1:nk=1", self.root / "out/clip.mp4"], capture_output=True, text=True).stdout.split()
        self.assertEqual(details[:4], ["h264", "1920", "1080", "yuv420p"])
        self.assertGreater(float(details[4]), 4)
        self.assertEqual(list(Path("/tmp").glob("capture-*")), [])

    def test_unknown_step_and_bad_name(self):
        for steps in ([{"run": "x"}], [{"shot": "../x"}]):
            self.assertEqual(self.capture(steps=steps).returncode, 1)


if __name__ == "__main__":
    unittest.main()
