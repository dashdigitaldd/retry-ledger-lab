"""Check the source tree with redacted Gitleaks output. Never persist the report."""

from pathlib import Path
import json
import hashlib
import os
import subprocess
import sys
import tempfile

REVIEWED = ()


def fingerprint(root, row):
    path = Path(row["File"])
    if not path.is_absolute():
        path = root / path
    if path.is_symlink() or path.resolve() != path:
        raise ValueError("Check scanner paths")
    rel = path.relative_to(root).as_posix()
    start, end = row["StartLine"], row["EndLine"]
    if start < 1 or start > end or end - start > 128:
        raise ValueError("Check scanner line range")
    lines = path.read_bytes().split(b"\n")
    if end > len(lines):
        raise ValueError("Review the source encoding")
    content = b"\n".join(x.rstrip(b"\r") for x in lines[start - 1 : end])
    return hashlib.sha256(
        row["RuleID"].encode() + b"\0" + rel.encode() + b"\0" + content
    ).hexdigest()


def scan(root, binary, accepted=()):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d)
        (f / "config.toml").write_text("[extend]\nuseDefault=true\n")
        (f / "empty").touch()
        cmd = [
            str(binary),
            "dir",
            "--redact=100",
            "--exit-code",
            "42",
            "--timeout",
            "240",
            "--ignore-gitleaks-allow",
            "--no-banner",
            "-c",
            "config.toml",
            "-i",
            "empty",
            "-f",
            "json",
            "-r",
            "-",
            str(root),
        ]
        r = subprocess.run(
            cmd,
            cwd=d,
            env={"HOME": d, "PATH": "/usr/bin:/bin"},
            capture_output=True,
            timeout=260,
        )
        if r.returncode not in (0, 42):
            raise ValueError("Check scanner setup")
        rows = json.loads(r.stdout)
        if not isinstance(rows, list) or bool(rows) != (r.returncode == 42):
            raise ValueError("Inconsistent scan")
        review = [
            row
            for row in rows
            if not accepted or fingerprint(root, row) not in accepted
        ]
        return {"review": len(review), "known": len(rows) - len(review)}


if __name__ == "__main__":
    root = Path.cwd().resolve()
    try:
        report = scan(root, Path(os.environ["RUNNER_TEMP"]) / "gitleaks", REVIEWED)
    except Exception:
        sys.exit("Could not complete the secret scan. Inspect privately.")
    print(
        "Secret scan. Previously reviewed matches:",
        report["known"],
        "New matches:",
        report["review"],
    )
    if report["review"]:
        sys.exit(
            "Run the redacted scanner privately. Keep matched values out of build logs."
        )
