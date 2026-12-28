"""clean.py deletes files, so every test works on its own scratch repository with its own temp folder."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLEAN = Path(__file__).resolve().parents[1] / "skills" / "orca-dev" / "scripts" / "clean.py"


class CleanTests(unittest.TestCase):
    def setUp(self):
        box = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, box, True)
        self.box, self.repo, self.temp = box, box / "проект с пробелом", box / "temp"
        self.temp.mkdir()
        self.env = {**os.environ, "HOME": str(box), "USERPROFILE": str(box), "TMPDIR": str(self.temp),
                    "TEMP": str(self.temp), "TMP": str(self.temp)}
        self.put(".gitignore", "dist\nbuild/\nnode_modules/\n__pycache__/\n.env\ndata/\n*.tsbuildinfo\n")
        self.put("package.json", "packages/api/package.json", "packages/api/src/main.ts", "tools/run.py")
        self.git("init", "-q")
        self.commit()

    def put(self, *paths):
        """put("a", "b") writes files; put(".gitignore", "text\\n") writes the text."""
        paths = {paths[0]: paths[1]} if paths[-1].endswith("\n") else dict.fromkeys(paths, "x")
        for path, text in paths.items():
            (self.repo / path).parent.mkdir(parents=True, exist_ok=True)
            (self.repo / path).write_text(text, encoding="utf-8")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=self.repo, check=True,
                       env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def clean(self, command, code=0):
        out = subprocess.run([sys.executable, "-B", str(CLEAN), command, str(self.repo)], env=self.env, timeout=60,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        text = out.stdout.decode("utf-8", "replace")
        self.assertEqual(out.returncode, code, text)
        return text

    def start(self):
        return self.tmp(self.clean("start"))

    def tmp(self, text):
        return Path(text.split("TMP: ", 1)[1].split(" (every", 1)[0])

    def files(self):
        return {p.relative_to(self.repo).as_posix() for p in self.repo.rglob("*")
                if p.is_file() and ".git" not in p.relative_to(self.repo).parts}

    def test_a_stage_leaves_only_what_was_there_and_what_it_committed(self):
        self.put("dist/old.js", ".env", "node_modules/lib/dist/index.js")
        before = self.files()
        tmp = self.start()
        (tmp / "copy of the app").mkdir()
        (tmp / "copy of the app" / "server.js").write_text("x", encoding="utf-8")
        folder = tmp.stat().st_ino
        self.assertEqual(self.tmp(self.clean("phase")), tmp)
        self.assertEqual((list(tmp.iterdir()), tmp.stat().st_ino), ([], folder))  # emptied, not made anew
        self.put("packages/api/src/new.ts")
        self.commit()
        self.put("packages/api/dist/main.js", "packages/api/tsconfig.tsbuildinfo", "tools/__pycache__/run.pyc", "dist/new.js")
        self.assertIn("not touched: dist", self.clean("finish"))
        self.assertEqual(self.files(), before | {"packages/api/src/new.ts", "dist/new.js"})
        self.assertEqual(list(self.temp.iterdir()), [])
        self.clean("finish", code=1)  # nothing is open any more, and it says so instead of passing

    def test_start_after_an_abandoned_stage_protects_what_the_user_built_since(self):
        tmp = self.start()
        (tmp / "brief.md").write_text("x", encoding="utf-8")
        self.put("dist/release-1.4.0.tgz")
        self.assertEqual(self.start(), tmp)
        self.assertEqual(list(tmp.iterdir()), [])
        self.clean("finish")
        self.assertIn("dist/release-1.4.0.tgz", self.files())

    def test_new_files_it_does_not_know_are_named_and_stay(self):
        self.start()
        mine = ["packages/api/src/build/index.ts", "data/base.sqlite", "node_modules/lib/build/index.js", "report.xml"]
        self.put(*mine)  # the first is source code that .gitignore hides by accident
        out = self.clean("finish")
        self.assertLessEqual(set(mine), self.files())
        for name in ("packages/api/src/build", "data", "node_modules", "report.xml"):
            self.assertIn(name, out)

    def test_build_folder_with_files_git_does_not_ignore_stays(self):
        self.put(".gitignore", "build/*.js\ndist/*.js\n")
        self.put("build/icon.png")
        self.commit()
        self.start()
        self.put("build/app.js", "dist/app.js", "dist/report.csv")
        self.clean("finish")
        self.assertLessEqual({"build/icon.png", "dist/report.csv"}, self.files())

    def test_worktree_in_a_build_folder_stays(self):
        self.start()
        self.git("worktree", "add", "-b", "gh-pages", "dist")
        self.put("dist/draft.md")
        self.assertIn("not deleted: dist", self.clean("finish"))
        self.assertIn("dist/draft.md", self.files())

    def test_old_tsbuildinfo_goes_with_the_new_dist(self):
        stale = {"packages/api/tsconfig.tsbuildinfo", "packages/api/node_modules/.cache/tsconfig.tsbuildinfo"}
        self.put("tsconfig.tsbuildinfo", *stale)
        self.start()
        self.put("packages/api/dist/main.js")
        self.clean("finish")
        self.assertTrue(stale.isdisjoint(self.files()))
        self.assertIn("tsconfig.tsbuildinfo", self.files())

    @unittest.skipIf(os.name == "nt", "symlinks need extra rights on Windows")
    def test_links_are_removed_and_their_targets_stay(self):
        target = self.box / "outside"
        target.mkdir()
        (target / "keep.txt").write_text("x", encoding="utf-8")
        tmp = self.start()
        (tmp / "link").symlink_to(target)
        (self.repo / "dist").symlink_to(target)
        self.clean("finish")
        self.assertFalse(os.path.lexists(self.repo / "dist"))
        self.assertTrue((target / "keep.txt").exists())

    @unittest.skipIf(os.name == "nt", "symlinks need extra rights on Windows")
    def test_a_link_in_place_of_the_temporary_folder_is_not_followed(self):
        target = self.box / "orca-dev-notes"
        target.mkdir()
        (target / "keep.txt").write_text("x", encoding="utf-8")
        tmp = self.start()
        tmp.rmdir()
        tmp.symlink_to(target)
        fresh = self.tmp(self.clean("phase"))
        self.assertNotEqual(fresh, tmp)
        self.clean("finish")
        self.assertFalse(fresh.exists())
        self.assertTrue((target / "keep.txt").exists())

    @unittest.skipIf(os.name == "nt", "folder rights work differently on Windows")
    def test_read_only_folder_is_deleted_and_rights_outside_do_not_change(self):
        tmp = self.start()
        (tmp / "mod").mkdir()
        (tmp / "mod" / "go.mod").write_text("x", encoding="utf-8")
        (tmp / "mod").chmod(0o555)
        self.repo.chmod(0o755)
        self.clean("finish")
        self.assertFalse(tmp.exists())
        self.assertEqual(self.repo.stat().st_mode & 0o777, 0o755)

    @unittest.skipIf(os.name == "nt", "Windows does not delete the folder of a running process")
    def test_a_running_copy_is_named_and_nothing_is_deleted_until_it_stops(self):
        tmp = self.start()
        copy = subprocess.Popen(["sleep", "60"], cwd=tmp)
        try:
            self.put("dist/app.js")
            self.assertIn(str(copy.pid), self.clean("finish", code=1))
            self.assertTrue(tmp.exists() and (self.repo / "dist").exists())
        finally:
            copy.kill()
            copy.wait()
        self.clean("finish")
        self.assertFalse(tmp.exists() or (self.repo / "dist").exists())

    def test_worktree_made_in_the_temporary_folder_leaves_no_record(self):
        tmp = self.start()
        self.git("worktree", "add", "--detach", str(tmp / "release"))
        self.clean("finish")
        out = subprocess.run(["git", "worktree", "list"], cwd=self.repo, stdout=subprocess.PIPE, env=self.env).stdout
        self.assertEqual(len(out.splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
