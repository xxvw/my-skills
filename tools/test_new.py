import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ProjectTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name).resolve()
        self.target = self.work / "開発用" / "new project"

    def run_new(self, target, script=ROOT / "new", **env):
        return subprocess.run(
            [sys.executable, str(script), str(target)], cwd=self.work,
            capture_output=True, text=True, env={**os.environ, **env},
        )

    def test_fresh_project(self):
        other = self.work / "other.git"
        result = self.run_new(self.target.relative_to(self.work), GIT_DIR=str(other))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(other.exists())
        self.assertTrue((self.target / ".git").is_dir())

        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.target, text=True)

        self.assertEqual(git("ls-files"), "")
        self.assertEqual(git("rev-list", "--all"), "")
        self.assertEqual(git("remote"), "")
        self.assertEqual({p.name for p in self.target.iterdir()}, {".git", ".agents", "AGENTS.md"})
        for path in (ROOT / "template").rglob("*"):
            if path.is_file() and path.name != ".DS_Store" and ".git" not in path.parts:
                copied = self.target / path.relative_to(ROOT / "template")
                self.assertFalse(copied.samefile(path))
                self.assertEqual(copied.read_bytes(), path.read_bytes())

    def test_no_overwrite(self):
        self.target.mkdir(parents=True)
        marker = self.target / "AGENTS.md"
        marker.write_text("keep")
        self.assertNotEqual(self.run_new(self.target).returncode, 0)
        self.assertEqual(list(self.target.iterdir()), [marker])
        self.assertEqual(marker.read_text(), "keep")

    def test_no_recursion(self):
        script = shutil.copy(ROOT / "new", self.work)
        template = self.work / "template"
        template.mkdir()
        (template / "AGENTS.md").touch()
        alias = self.work / "alias"
        alias.symlink_to(template, target_is_directory=True)
        self.assertNotEqual(self.run_new(alias / "child", script).returncode, 0)
        self.assertFalse((template / "child").exists())

    def test_failed_git_init(self):
        self.assertNotEqual(self.run_new(self.target, PATH="").returncode, 0)
        self.assertFalse(self.target.exists())


if __name__ == "__main__":
    unittest.main()
