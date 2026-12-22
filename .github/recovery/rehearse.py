"""Ephemeral recovery rehearsal. No deployment, provider credentials, or application connections."""

import argparse
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path


def check(ok, message):
    if not ok:
        raise ValueError(message)


def command(args, cwd, data=None, env=None):
    r = subprocess.run(
        args, cwd=cwd, input=data, capture_output=True, timeout=420, env=env
    )
    if r.returncode:
        # Never include SQL, client data, matched strings or environment values in CI output.
        raise ValueError(Path(args[0]).name + " failed with exit " + str(r.returncode))
    return r.stdout.strip()


def restore_git(root, folder):
    env = {
        "HOME": str(folder),
        "PATH": "/usr/bin:/bin:/opt/homebrew/bin",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_ALLOW_PROTOCOL": "file",
        "LC_ALL": "C",
    }

    def run(where, *args):
        return command(
            [
                "git",
                "-c",
                "core.hooksPath=" + os.devnull,
                "-c",
                "core.fsmonitor=false",
                *args,
            ],
            where,
            env=env,
        )

    check(
        run(root, "rev-parse", "--is-shallow-repository") == b"false",
        "Full history is needed for a self-contained bundle",
    )
    rev = run(root, "rev-parse", "HEAD").decode()
    parent = run(root, "rev-list", "--parents", "-1", "HEAD").decode().split()
    old = parent[1] if len(parent) > 1 else rev
    bundle = folder / "source.bundle"
    run(root, "bundle", "create", str(bundle), "HEAD")
    dest = folder / "restored.git"
    run(folder, "init", "--bare", "-q", str(dest))
    run(dest, "bundle", "verify", str(bundle))
    run(dest, "fetch", "--quiet", "--no-tags", str(bundle), "HEAD:refs/heads/restored")
    run(dest, "symbolic-ref", "HEAD", "refs/heads/restored")
    run(dest, "fsck", "--full", "--no-reflogs", "--no-dangling", "--no-progress")
    for wanted in (rev, old, rev):
        run(dest, "update-ref", "refs/heads/restored", wanted)
        check(run(dest, "rev-parse", "HEAD").decode() == wanted, "Restored ref differs")
        files = run(root, "ls-tree", "-rz", wanted)
        check(
            files and run(dest, "ls-tree", "-rz", "HEAD") == files,
            "Restored paths, modes or object IDs differ",
        )
        check(
            b"160000 commit " not in files,
            "Linked repositories need their own recovery test",
        )
    print(
        "Verified independent Git bundle, object integrity and",
        "parent rollback and return" if old != rev else "initial revision restore",
    )


if __name__ == "__main__":
    check(sys.argv[1:] == ["source"], "Choose the source rehearsal")
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="rehearsal-") as tmp:
        restore_git(Path.cwd().resolve(), Path(tmp).resolve())
