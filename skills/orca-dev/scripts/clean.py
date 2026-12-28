#!/usr/bin/env python3
"""Clean up after a stage of orca-dev (Windows: py -3 clean.py).

  python3 clean.py start  [worktree]   remember what is there already, print the stage's folder for temporary files
  python3 clean.py phase  [worktree]   empty that folder and print it again
  python3 clean.py finish [worktree]   delete that folder and the build output that is new since `start`, then look again

Exit code 0: clean. 1: something is left, the output says what. 2: it could not work at all.

In the worktree it deletes only what git ignores, what was not there at `start` and what is known build output lying
next to the project's own files. Everything else that is new is named and stays. The one exception is an old tsbuildinfo
beside a deleted folder or in its .cache: with it tsc would report success and build nothing.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from fnmatch import fnmatch
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

CACHES = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".next", ".nuxt", ".svelte-kit", ".turbo",
          ".parcel-cache", ".nyc_output", "htmlcov", "playwright-report", "blob-report", "test-results", "storybook-static"}
CACHE_FILES = ("*.pyc", "*.tsbuildinfo", ".coverage", ".coverage.*", ".eslintcache")
# Source folders have these names too, so they count only beside one of the manifests.
OUTPUTS = {"dist", "build", "target", "coverage"}
MANIFESTS = {"package.json", "tsconfig.json", "pyproject.toml", "setup.py", "setup.cfg", "Cargo.toml", "pom.xml",
             "build.gradle", "build.gradle.kts", "go.mod", "CMakeLists.txt", "Makefile"}
PREFIX = "orca-dev-"


def git(root: Path, *args: str) -> str:
    out = subprocess.run(["git", "--no-optional-locks", "-C", str(root), *args], stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE)
    if out.returncode:
        raise OSError("git %s: %s" % (args[0], os.fsdecode(out.stderr).strip()))
    return os.fsdecode(out.stdout)


def parents(path: str) -> List[str]:
    """a/b/c -> ['', 'a', 'a/b']"""
    parts = path.split("/")
    return ["/".join(parts[:i]) for i in range(len(parts))]


def outside_git(root: Path) -> Dict[str, List[str]]:
    """Paths git ignores ('!!') and paths it does not know ('??')."""
    found: Dict[str, List[str]] = {"!!": [], "??": []}
    for entry in git(root, "status", "--porcelain", "-z", "--no-renames", "--ignore-submodules=all",
                     "--untracked-files=normal", "--ignored=matching").split("\0"):
        if entry[:2] in found:
            found[entry[:2]].append(entry[3:].rstrip("/"))
    return found


def look(root: Path, before: Iterable[str]) -> Tuple[Set[str], Set[str], Set[str]]:
    """Paths outside git: new build output, everything else that is new, build folders from before `start`."""
    tracked = set(git(root, "ls-files", "-z").split("\0")) - {""}
    ours = {folder.casefold() for path in tracked for folder in parents(path)} | {""}  # Build is build on macOS
    outside = outside_git(root)
    loose = {folder.casefold() for path in outside["??"] for folder in parents(path) + [path]}
    before = set(before)
    around = {folder for path in before for folder in parents(path)} - {""}

    def build_output(path: str) -> Optional[str]:
        for folder, here in zip(parents(path), parents(path)[1:] + [path]):
            if folder.casefold() not in ours:
                return None
            name = here.rsplit("/", 1)[-1]
            beside_manifest = any((folder + "/" + m).lstrip("/") in tracked for m in MANIFESTS)
            if name in CACHES or (name in OUTPUTS and beside_manifest) or \
                    (here == path and any(fnmatch(name, pattern) for pattern in CACHE_FILES)):
                holds_more = here.casefold() in ours or here.casefold() in loose
                return None if holds_more or (root / here / ".git").exists() else here  # .git: `git worktree add dist`
        return None

    def is_old(path: str) -> bool:
        return path in before or path in around or not before.isdisjoint(parents(path))

    junk, unknown, old = set(), {path for path in outside["??"] if not is_old(path)}, set()
    for path in outside["!!"]:
        output = build_output(path)
        if not is_old(output or path):
            (junk if output else unknown).add(output or path)
        elif output and Path(output).name in OUTPUTS:
            old.add(output)
    beside = {parents(path)[-1] for path in junk if Path(path).name in OUTPUTS}
    info = {found.relative_to(root).as_posix() for folder in beside
            for pattern in ("*.tsbuildinfo", ".cache/*tsbuildinfo*", "node_modules/.cache/*tsbuildinfo*")
            for found in (root / folder).glob(pattern) if found.is_file() and root in found.resolve().parents}
    return junk | (info - tracked), unknown, old


def short(paths: Iterable[str]) -> str:
    names = sorted(paths)
    return ", ".join(names[:20]) + (" and %d more" % (len(names) - 20) if len(names) > 20 else "")


def size(path: Path) -> int:
    if path.is_symlink() or not path.is_dir():
        return path.lstat().st_size
    return sum(os.lstat(os.path.join(folder, name)).st_size for folder, _, names in os.walk(path) for name in names)


def delete(path: Path) -> int:
    """Delete without following links. What could not be deleted is found by the second look."""
    def unlock(func, target, _error):  # a read-only file on Windows, a read-only folder elsewhere (Go module cache)
        locked = Path(target) if os.name == "nt" else Path(target).parent
        if func in (os.unlink, os.rmdir) and (locked == path or path in locked.parents):
            os.chmod(locked, 0o700)
            func(target)

    try:
        freed = size(path)
        if path.is_symlink() or not path.is_dir():
            path.unlink()
        else:
            shutil.rmtree(path, **{"onexc" if sys.version_info >= (3, 12) else "onerror": unlock})
        return freed
    except OSError as exc:
        print("could not delete %s: %s" % (path, exc))
        return 0


def running_in(tmp: Path) -> List[str]:
    """Processes whose current folder is inside tmp. Not checked on Windows: there such a folder cannot be deleted."""
    found = []
    if Path("/proc/self/cwd").exists():
        for link in Path("/proc").glob("[0-9]*/cwd"):
            try:
                found.append((link.parent.name, (link.parent / "comm").read_text(errors="replace").strip(), os.readlink(link)))
            except OSError:
                continue  # it has ended, or it belongs to another user
    elif shutil.which("lsof"):
        out = subprocess.run(["lsof", "-a", "-d", "cwd", "-F", "pcn"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        pid = name = ""
        for line in os.fsdecode(out.stdout).splitlines():
            if line[:1] == "p":
                pid = line[1:]
            elif line[:1] == "c":
                name = line[1:]
            elif line[:1] == "n":
                found.append((pid, name, line[1:]))
    return ["%s %s" % (pid, name) for pid, name, cwd in found if (cwd + "/").startswith(str(tmp) + "/")]


def delete_tmp(root: Path, tmp: Path, paths: Iterable[Path]) -> int:
    freed = sum(delete(path) for path in paths)
    for line in git(root, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree ") and tmp in Path(line[9:]).parents and not Path(line[9:]).exists():
            git(root, "worktree", "remove", "--force", line[9:])  # its folder is gone, this is the record in .git
    return freed


def print_tmp(tmp: str) -> None:
    print("TMP: %s (every log, probe and copy goes there; run commands with %s set to it)" %
          (tmp, "TEMP and TMP" if os.name == "nt" else "TMPDIR"))


def start(root: Path, state: Path) -> int:
    """Always a new list: with the list of an abandoned stage `finish` would delete what the user built after it."""
    found = outside_git(root)
    if state.exists():
        if clean(root, state, False):
            return 1
        tmp = json.loads(state.read_text(encoding="utf-8"))["tmp"]
    else:
        tmp = tempfile.mkdtemp(prefix=PREFIX)  # not resolved: a longer path breaks the sockets some tools put there
        print_tmp(tmp)
    state.write_text(json.dumps({"tmp": tmp, "before": found["!!"] + found["??"]}), encoding="utf-8")
    return 0


def clean(root: Path, state: Path, finish: bool) -> int:
    if not state.exists():
        print("no `start` in this worktree, or the stage is finished already: nothing deleted")
        return 1
    data = json.loads(state.read_text(encoding="utf-8"))
    tmp = Path(data["tmp"]).parent.resolve() / Path(data["tmp"]).name
    if not tmp.name.startswith(PREFIX):
        raise OSError("%s is not a folder of this script" % tmp)
    # /tmp may be shared: once the folder is gone (a reboot), its name can belong to somebody else. So `phase` keeps it.
    ours = tmp.is_dir() and not tmp.is_symlink() and (os.name == "nt" or tmp.stat().st_uid == os.getuid())
    alive = running_in(tmp)
    if alive:
        print("NOT clean, nothing deleted. Still running in %s, stop them and repeat: %s" % (tmp, "; ".join(alive)))
        return 1
    freed = delete_tmp(root, tmp, [] if not ours else [tmp] if finish else list(tmp.iterdir()))
    left = [str(tmp)] if ours and tmp.exists() else []
    if not finish:
        if not ours:
            data["tmp"] = tempfile.mkdtemp(prefix=PREFIX)
            state.write_text(json.dumps(data), encoding="utf-8")
        left = [str(path) for path in Path(data["tmp"]).iterdir()]
        print("%.1f MB deleted: temporary files" % (freed / 1e6))
        print_tmp(data["tmp"])
    else:
        junk = look(root, data["before"])[0]
        freed += sum(delete(root / path) for path in sorted(junk))
        print("%.1f MB deleted: temporary files%s" % (freed / 1e6, ", " + short(junk) if junk else ""))
        still, unknown, old = look(root, data["before"])
        left += sorted(still)
        if old:
            print("there before `start`, not touched: %s" % short(old))
        if unknown:
            print("new, not in git, not deleted: %s\n(source code hidden by .gitignore? commit it; otherwise name it in the "
                  "report)" % short(unknown))
        if not left:
            state.unlink()
    print("NOT clean, left: %s" % short(left) if left else "clean")
    return 1 if left else 0


def main(argv: List[str]) -> int:
    if len(argv) not in (1, 2) or argv[0] not in ("start", "phase", "finish"):
        print(__doc__.strip())
        return 0 if argv in (["-h"], ["--help"]) else 2
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        root = Path(git(Path(argv[1] if len(argv) == 2 else "."), "rev-parse", "--show-toplevel").rstrip("\r\n"))
        state = Path(git(root, "rev-parse", "--absolute-git-dir").rstrip("\r\n")) / "orca-dev.json"
        return start(root, state) if argv[0] == "start" else clean(root, state, argv[0] == "finish")
    except (OSError, ValueError, KeyError) as exc:
        print("clean.py stopped: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
