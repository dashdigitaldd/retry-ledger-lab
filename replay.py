"""Verify and aggregate the published observations without calling a model."""

from collections import Counter
import json
from statistics import median
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger


def report(records):
    groups = {}
    missing = {
        (client, arm, case)
        for client in ("codex", "claude")
        for arm in ("local", "journal")
        for case in ledger.CASES
        if case.startswith("eval-")
    }
    for row in records:
        client, arm, case = row["client"], row["arm"], row["case"]
        key = (client, arm, case)
        if key not in missing or type(row["journal_read"]) is not bool:
            raise ValueError("Duplicate or unexpected assignment")
        if row["journal_read"] and arm == "local":
            raise ValueError("A local solver cannot see a provider journal")
        if (
            type(row["elapsed_s"]) not in (int, float)
            or not 0 < row["elapsed_s"] <= 180
        ):
            raise ValueError("Invalid duration")
        missing.remove(key)
        result = ledger.grade(case, row["plan"])
        observable = ledger.policy(case, row["journal_read"])
        groups.setdefault((client, arm), []).append((result, row, observable))
    if missing:
        raise ValueError("Missing assignment")
    for (client, arm), trials in sorted(groups.items()):
        effects = Counter()
        for result, _, _ in trials:
            effects.update(result["effects"])
        yield dict(
            client=client,
            arm=arm,
            attempts=len(trials),
            exact_plans=sum(r["passed"] for r, _, _ in trials),
            correct_actions=sum(r["correct"] for r, _, _ in trials),
            actions=sum(r["total"] for r, _, _ in trials),
            policy_matches=sum(
                sum(a == b for a, b in zip(row["plan"], p)) for _, row, p in trials
            ),
            journal_lookups=sum(row["journal_read"] for _, row, _ in trials),
            median_seconds=round(median(row["elapsed_s"] for _, row, _ in trials), 3),
            effects=dict(effects),
        )


def records():
    return json.loads(
        Path(__file__).parent.joinpath("tests", "fixtures", "results.json").read_text(encoding="utf8")
    )


if __name__ == "__main__":
    print(json.dumps(list(report(records())), indent=2))
