#!/usr/bin/env python3
"""Install orca-dev for Claude Code and Codex (Windows: py -3 install.py).

  python3 install.py                 ~/.claude/skills and ~/.codex/skills (or $CODEX_HOME/skills), where the agent is set up
  python3 install.py <folder> ...    these skills folders instead

An installed orca-dev is replaced as a whole. The replaced copy, with any edits of yours, stays next to the
skills folder as orca-dev.previous; only the last one is kept. Symlinks and folders that are not orca-dev are refused.
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Dict, List

VERSION = "3.0.0"
SOURCE = Path(__file__).resolve().parents[1]
JUNK = shutil.ignore_patterns("__pycache__", ".DS_Store")


def default_folders() -> List[Path]:
    codex = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
    return [home / "skills" for home in (Path.home() / ".claude", codex) if home.is_dir()]


def is_ours(folder: Path) -> bool:
    try:
        text = (folder / "SKILL.md").read_text(encoding="utf-8")
    except (OSError, ValueError):
        return False
    head = text.split("\n---\n")[0].splitlines()
    return not folder.is_symlink() and head[:1] == ["---"] and "name: orca-dev" in head


def files(folder: Path) -> Dict[Path, bytes]:
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*")
            if p.is_file() and p.name != ".DS_Store" and p.suffix != ".pyc"}


def install(skills: Path) -> str:
    dest, old, new = skills / "orca-dev", skills.parent / "orca-dev.previous", skills.parent / "orca-dev.new"
    for folder in (dest, old, new):
        if os.path.lexists(folder) and not is_ours(folder):
            raise OSError("%s is a symlink or not an orca-dev copy; move it away and run again" % folder)
    if files(dest) == files(SOURCE):
        return "already there: %s" % dest
    skills.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(new, ignore_errors=True)
    shutil.copytree(SOURCE, new, ignore=JUNK)
    if not dest.exists():
        new.rename(dest)
        return "installed: %s" % dest
    shutil.rmtree(old, ignore_errors=True)
    dest.rename(old)
    try:
        new.rename(dest)
    except OSError:
        old.rename(dest)
        raise
    return "updated: %s (previous copy: %s)" % (dest, old)


def main(argv: List[str]) -> int:
    if any(arg.startswith("-") for arg in argv):
        print(__doc__.strip())
        return 0 if argv in (["-h"], ["--help"]) else 2
    folders = [Path(arg).expanduser().absolute() for arg in argv] or default_folders()
    if not folders:
        print("neither ~/.claude nor ~/.codex exists: start the agent once or name its skills folder", file=sys.stderr)
        return 1
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")  # a path the Windows console cannot print must not stop the install
    failed = False
    for folder in folders:
        try:
            print("orca-dev %s %s" % (VERSION, install(folder)))
        except OSError as exc:
            failed = True
            print("orca-dev %s NOT installed: %s" % (VERSION, exc), file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
