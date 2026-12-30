#!/usr/bin/env python3
"""Check images and clips before they go into a post.

  media.py check FILE...        format, size, length, and what can be read in it
  media.py sheet CLIP OUT.png   frames of a clip side by side, to look at it

Text is read from the picture with tesseract, plus the page text that
capture.mjs saves beside each file. Reading can miss things, so also look.
Exit codes: 0 usable (read the notes), 1 must be fixed.
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import check_names

MB = 1024 * 1024
KINDS = {**dict.fromkeys([".png", ".jpg", ".jpeg", ".webp"], "image"), ".gif": "gif",
         **dict.fromkeys([".mp4", ".mov", ".m4v"], "video")}
START = {".png": b"\x89PNG", ".jpg": b"\xff\xd8", ".jpeg": b"\xff\xd8", ".webp": b"RIFF",
         ".gif": b"GIF8"}
# LinkedIn's limits as listed by Buffer, and 100 MB for uploads from a computer.
LARGEST = {"image": 10 * MB, "gif": 10 * MB, "video": 100 * MB}
SECONDS = {"gif": (3, 60), "video": (3, 1800)}
SMALLEST_VIDEO = 75 * 1024
MAX_IMAGES = 20
FRAMES = 12  # frames of a clip that are read

# Reading a picture often turns "_" into a space, so both are accepted.
SECRETS = re.compile(
    r"\b(sk-[\w-]{16,}|gh[opsu][_ ]\w{20,}|github[_ ]pat[_ ]\w{20,}|AKIA[0-9A-Z]{12,}|AIza[\w-]{30,}"
    r"|xox[abprs]-[\w-]{10,}|eyJ[\w-]{10,}\.[\w-]{10,}|BEGIN [A-Z ]*PRIVATE KEY"
    r"|(?:api[_ -]?key|secret|token|password|senha)\s*[=:]\s*[\"']?(?:\w{1,6} )?(?=\S*\d)[\w./+-]{8,}"
    r"|bearer\s+[\w.-]{16,})", re.IGNORECASE)
PERSONAL = {
    "an email address": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "what looks like a CPF": re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),
    "what looks like a phone number": re.compile(r"\+\d[\d ()-]{8,}\d|\(\d{2}\) ?9?\d{4}-\d{4}"),
    "a path on a computer": re.compile(r"(?:/home/|/Users/|C:\\Users\\)\w+"),
}


def kind(path):
    return KINDS.get(Path(path).suffix.lower())


def run(*command):
    return subprocess.run(list(map(str, command)), capture_output=True, text=True,
                          errors="replace", timeout=60)


def length(path):
    """Seconds, or None if it can't be measured here."""
    if not shutil.which("ffprobe"):
        return None
    out = run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path)
    try:
        return float(out.stdout)
    except ValueError:
        return 0.0


def format_problems(path):
    path, what = Path(path), kind(path)
    if not what:
        return [f"{path.suffix or 'this file type'} isn't supported; use PNG, JPG, WebP, GIF or MP4"]
    size, problems = path.stat().st_size, []
    with path.open("rb") as f:
        if not f.read(8).startswith(START.get(path.suffix.lower(), b"")):
            problems.append("the content doesn't match the file extension")
    if size > LARGEST[what]:
        problems.append(f"{size / MB:.1f} MB, over the limit of {LARGEST[what] // MB} MB")
    if what in SECONDS:
        low, high = SECONDS[what]
        seconds = length(path)
        if seconds is not None and not low <= seconds <= high:
            problems.append(f"{seconds:.1f} seconds; it must be {low} to {high}")
        if what == "video" and size < SMALLEST_VIDEO:
            problems.append("under 75 KB, too small for LinkedIn; show more happening")
    return problems


def set_problems(paths):
    """Problems with the files as a group."""
    kinds = [kind(p) for p in paths]
    if len(kinds) > 1 and ("video" in kinds or "gif" in kinds):
        return ["a post takes one clip or GIF alone, or only images"]
    return [f"at most {MAX_IMAGES} images"] if len(kinds) > MAX_IMAGES else []


def page_text(path):
    """What capture.mjs saw on the page, if the file hasn't changed since."""
    try:
        saved = json.loads(Path(f"{path}.json").read_text())
        same = saved["sha256"] == hashlib.sha256(Path(path).read_bytes()).hexdigest()
        return saved["text"] if same else ""
    except (OSError, ValueError, KeyError):
        return ""


def read_picture(path):
    """Text found in an image or in frames of a clip, or None if it can't be read."""
    if not shutil.which("tesseract"):
        return None
    languages = [x for x in run("tesseract", "--list-langs").stdout.split() if x in ("eng", "por")]
    if not languages:
        return None
    with tempfile.TemporaryDirectory() as folder:
        images = [path]
        if kind(path) != "image":
            if not shutil.which("ffmpeg"):
                return None
            rate = FRAMES / max(length(path) or FRAMES, 1)
            run("ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={min(rate, 1):.4f}",
                "-frames:v", FRAMES, f"{folder}/%02d.png")
            images = sorted(Path(folder).glob("*.png"))
        return "\n".join(run("tesseract", image, "-", "-l", "+".join(languages)).stdout
                         for image in images)


def inspect(path, projects, config=None):
    """Return (problems that block, notes to look at)."""
    problems = format_problems(path)
    if problems:
        return problems, []
    seen, notes = read_picture(path), []
    if seen is None:
        notes.append("the text in it couldn't be read here, so look at it closely")
    text = f"{Path(path).name}\n{seen or ''}\n{page_text(path)}"
    names = {(term, reason) for _, term, reason in check_names.check(projects or [], text)}
    problems += [f"shows {term} ({reason})" for term, reason in sorted(names)]
    if SECRETS.search(text):
        problems.append("shows what looks like a key, token or password")
    notes += [f"shows {what}" for what, pattern in PERSONAL.items() if pattern.search(text)]
    if projects is not None and config:
        notes += [f"shows {folder}, a project folder that isn't listed"
                  for folder in check_names.unlisted_folders(config, projects)
                  if check_names.find(folder, text)]
    return problems, notes


def sheet(clip, target):
    seconds = length(clip) or 9
    out = run("ffmpeg", "-y", "-v", "error", "-i", clip, "-vf",
              f"fps={9 / seconds:.4f},scale=640:-2,tile=3x3", "-frames:v", 1, target)
    if out.returncode:
        raise ValueError(out.stderr.strip())
    print(target)


def main(args):
    if len(args) == 3 and args[0] == "sheet":
        try:
            sheet(*args[1:])
            return 0
        except (OSError, ValueError) as error:
            print(f"could not do it: {error}", file=sys.stderr)
            return 1
    if len(args) < 2 or args[0] != "check":
        print(__doc__, file=sys.stderr)
        return 1
    bad = False
    try:
        config = check_names.config_path()
        projects = check_names.load(config)
        for path in args[1:]:
            problems, notes = inspect(path, projects, config)
            bad = bad or bool(problems)
            print(f"{path}: {'fix this first' if problems else 'nothing blocking found'}")
            for line in [*problems, *(f"look: {n}" for n in notes)]:
                print(f"  {line}")
        for problem in set_problems(args[1:]):
            bad = True
            print(problem)
        if projects is None:
            print("no project list yet, so no names were checked")
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"could not check: {error}", file=sys.stderr)
        return 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
