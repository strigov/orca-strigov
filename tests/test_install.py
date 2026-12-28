"""Installer and package checks. Every run gets a temporary home, so a mistake cannot reach the real one."""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "orca-dev"


def tree(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"}


class InstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        (self.home / ".claude").mkdir()

    def install(self, *args, script=SKILL / "scripts" / "install.py", **env):
        env = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home), "CODEX_HOME": "", **env}
        return subprocess.run([sys.executable, "-B", str(script), *map(str, args)], env=env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)

    def old_copy(self, skills):
        """A 2.x copy: it has files the new version no longer ships, and an edit by its owner."""
        copy = skills / "orca-dev"
        (copy / "prompts").mkdir(parents=True)
        (copy / "SKILL.md").write_text("---\nname: orca-dev\ndescription: old\n---\nedited\n", encoding="utf-8")
        (copy / "prompts" / "plan-review.md").write_text("old", encoding="utf-8")
        return copy

    def test_installs_for_the_agents_that_are_set_up(self):
        codex = self.home / "codex home"
        codex.mkdir()
        out = self.install(CODEX_HOME=str(codex))
        self.assertEqual(out.returncode, 0, out.stdout)
        for skills in (self.home / ".claude" / "skills", codex / "skills"):
            self.assertEqual(tree(skills / "orca-dev"), tree(SKILL))

    def test_update_keeps_the_previous_copy_and_a_second_run_does_not_lose_it(self):
        skills = self.home / ".claude" / "skills"
        before = tree(self.old_copy(skills))
        for _ in range(2):
            out = self.install()
            self.assertEqual(out.returncode, 0, out.stdout)
            self.assertEqual(tree(skills / "orca-dev"), tree(SKILL))
            self.assertEqual(tree(skills.parent / "orca-dev.previous"), before)
        self.assertEqual([p.name for p in skills.iterdir()], ["orca-dev"])
        self.assertFalse((self.home / ".codex").exists())

    def test_named_folder_and_a_run_from_the_installed_copy(self):
        skills = self.home / ".agents" / "skills"
        self.assertEqual(self.install(skills).returncode, 0)
        self.assertFalse((self.home / ".claude" / "skills").exists())
        out = self.install(skills, script=skills / "orca-dev" / "scripts" / "install.py")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertEqual(tree(skills / "orca-dev"), tree(SKILL))

    def test_refuses_a_foreign_folder(self):
        foreign = self.home / ".claude" / "skills" / "orca-dev"
        foreign.mkdir(parents=True)
        (foreign / "SKILL.md").write_text("---\nname: other\n---\n", encoding="utf-8")
        before = tree(foreign)
        out = self.install()
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertEqual(tree(foreign), before)

    @unittest.skipIf(os.name == "nt", "symlinks need extra rights on Windows")
    def test_refuses_a_symlink(self):
        checkout = self.old_copy(self.home / "checkout")
        before = tree(checkout)
        skills = self.home / ".claude" / "skills"
        skills.mkdir()
        (skills / "orca-dev").symlink_to(checkout)
        self.assertEqual(self.install().returncode, 1)
        self.assertTrue((skills / "orca-dev").is_symlink())
        self.assertEqual(tree(checkout), before)

    def test_unknown_option_changes_nothing(self):
        self.assertEqual(self.install("--agent", "claude").returncode, 2)
        self.assertEqual(list((self.home / ".claude").iterdir()), [])


class PackageTests(unittest.TestCase):
    def test_every_named_prompt_exists_and_every_prompt_is_named(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual({p.name for p in (SKILL / "prompts").glob("*.md")},
                         set(re.findall(r"`(?:prompts/)?([a-z]+\.md)`", skill)))

    def test_neither_agent_starts_the_skill_on_its_own(self):
        head = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---\n")[1]
        self.assertIn("\ndisable-model-invocation: true\n", head)
        self.assertIn("allow_implicit_invocation: false", (SKILL / "agents" / "openai.yaml").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
