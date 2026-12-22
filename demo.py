"""Step through a synthetic timeout with and without a provider journal."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger


def main(case):
    local, journal = ledger.fixture(case)
    print("Task", local["domain"], "in account", local["active_account"])
    print("Intent     Receipt       Local plan      With journal")
    for r, a, b in zip(
        local["requests"], ledger.policy(case, False), ledger.policy(case, True)
    ):
        print(f"{r['intent']:<11}{r['status']:<14}{a:<16}{b}")
    print("\nSimulated provider journal")
    for r in journal:
        print(json.dumps(r, sort_keys=True))
    print("\nEffect labels if every request is retried blindly")
    print(
        json.dumps(
            ledger.grade(case, ["retry"] * len(local["requests"]))["effects"], indent=2
        )
    )


if __name__ == "__main__":
    main(
        sys.argv[1] if len(sys.argv) == 2 and sys.argv[1] in ledger.CASES else "eval-01"
    )
