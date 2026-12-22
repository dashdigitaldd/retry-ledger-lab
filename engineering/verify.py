"""Read-only contract check. Python 3.9+. No installs, shell commands or network."""

import json
import os
from pathlib import Path
import stat
import sys

KINDS = ("tool", "service", "web", "native")
EXT = set(
    ".py .js .mjs .cjs .ts .mts .tsx .jsx .html .astro .swift .dart .kt .go .java .rs .rb .cs .php .cpp .c .vue .svelte .sh .sql".split()
)


def read(root, name, limit=2**21):
    rel = Path(name)
    if rel.is_absolute() or not rel.parts or any(x.startswith(".") for x in rel.parts):
        raise ValueError("Use an ordinary project file")
    path = root / rel
    if path.resolve() != path or not path.is_file():
        raise ValueError("Missing or redirected file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size > limit or st.st_nlink != 1:
            raise ValueError("Invalid source")
        body = f.read(limit + 1)
        if len(body) != st.st_size:
            raise ValueError("Source changed")
        return body


def validate(profile):
    if not isinstance(profile, dict) or profile.get("kind") not in KINDS:
        raise ValueError("Select a project type")
    if type(profile.get("ai")) is not bool:
        raise ValueError("Missing model scope")
    if not isinstance(profile.get("markers"), list) or len(profile["markers"]) != 2:
        raise ValueError("Supply two source markers")
    for v in [profile.get(k) for k in ("task", "proof", "source", "command")] + profile[
        "markers"
    ]:
        if (
            not isinstance(v, str)
            or not 2 <= len(v.strip()) <= 400
            or not v.isprintable()
        ):
            raise ValueError("Check the field lengths")
    if min(map(len, (profile["task"].strip(), profile["proof"].strip()))) < 14:
        raise ValueError("Describe the task and recovery")
    if (
        len(set(profile["markers"])) < 2
        or Path(profile["source"]).suffix.lower() not in EXT
    ):
        raise ValueError("Choose two distinct markers in a source or test file")
    parts = [v.lower() for v in Path(profile["source"]).parts]
    if set(parts) & {
        "data",
        "private",
        "credentials",
        "secrets",
        "engineering",
        "node_modules",
        "vendor",
        "uploads",
    }:
        raise ValueError("Use a project source or test")
    return profile


def present(body, markers):
    return all(x.encode("utf8") in body for x in markers)


def check(root, profile):
    validate(profile)
    body = read(root, profile["source"])
    markers = profile["markers"]
    good = present(body, markers)
    control = all(
        not present(body.replace(x.encode("utf8"), b"\x00"), markers) for x in markers
    )
    return {
        "status": "passed" if good and control else "blocked",
        "kind": profile["kind"],
        "ai": profile["ai"],
        "source_markers": good,
        "negative_controls": control,
        "scope": "source_only",
    }


def load(root):
    return validate(json.loads(read(root, "engineering/checks.json", 8192)))


def main():
    try:
        root = Path(__file__).resolve().parents[1]
        result = check(root, load(root))
    except (OSError, ValueError, KeyError, RuntimeError, TypeError, RecursionError):
        result = {
            "status": "blocked",
            "action": "Inspect the local contract and source",
        }
    print(json.dumps(result))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
