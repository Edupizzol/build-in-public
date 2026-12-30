import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

SCRIPTS = Path(__file__).parents[1] / "skills/build-in-public/scripts"


class ScriptCase(unittest.TestCase):
    """Runs the scripts with their own config, data and git identity."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.config = self.root / "projects.toml"
        self.data = self.root / "data"
        self.env = {**os.environ, "BUILD_IN_PUBLIC_CONFIG": str(self.config),
                    "BUILD_IN_PUBLIC_DATA": str(self.data), "HOME": str(self.root),
                    "GIT_CONFIG_NOSYSTEM": "1"}
        for name in list(self.env):
            if name.startswith("GIT_") and name != "GIT_CONFIG_NOSYSTEM":
                del self.env[name]

    def script(self, name, *args, text="", cwd=None):
        return subprocess.run([sys.executable, SCRIPTS / name, *map(str, args)], input=text,
                              capture_output=True, text=True, env=self.env, cwd=cwd or self.root)

    def image(self, name="screen.png", shade=200, shows=None):
        """A small real PNG. "shows" is the page text saved beside a capture."""
        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data
                    + struct.pack(">I", zlib.crc32(kind + data)))
        path = self.root / name
        path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 60, 60, 8, 0, 0, 0, 0))
                         + chunk(b"IDAT", zlib.compress((b"\0" + bytes([shade]) * 60) * 60)) + chunk(b"IEND", b""))
        if shows is not None:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            Path(f"{path}.json").write_text(json.dumps({"sha256": digest, "text": shows}))
        return path

    def git(self, folder, *args):
        return subprocess.run(["git", "-C", str(folder), *args], check=True,
                              capture_output=True, text=True, env=self.env).stdout

    def repo(self, name):
        folder = self.root / name
        folder.mkdir(parents=True, exist_ok=True)
        self.git(folder, "init", "-q")
        self.git(folder, "config", "user.name", "Robin Example")
        self.git(folder, "config", "user.email", "robin@example.com")
        return folder

    def commit(self, folder, message, file="notes.md", author=None):
        path = folder / file
        path.write_text(path.read_text() + "x" if path.exists() else "x")
        self.git(folder, "add", file)
        extra = ["--author", author] if author else []
        self.git(folder, "commit", "-qm", message, *extra)
