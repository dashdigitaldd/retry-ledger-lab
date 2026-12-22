"""Deterministic recovery decisions on a tiny synthetic provider.

The solver sees local events and, in the instrumented arm, the provider journal.
A submitted plan is data. Nothing in a plan is ever executed as code.
"""

import json
from collections import Counter

ACTIONS = ("confirm", "retry", "wait", "review", "reject")
RULES = (
    "Return one action for each local request, in order. The provider has no automatic "
    "deduplication. Keys are (account, intent). Different intents with identical payloads "
    "are different operations. Only the current account may act. Reject a foreign account "
    "or reuse of a key for different content. Never replay an older revision over a newer "
    "one. Use the highest sequence number, not delivery order. Confirm a matching committed "
    "effect. Retry only a definitively absent operation or a confirmed rollback with budget "
    "left. Retry keeps the original key. Wait for an unresolved outcome. Review a partial "
    "effect, a superseded revision, or an absent operation with zero remaining retries. "
    "A local timeout alone proves nothing. Provider journals, when available, are complete "
    "for these keys. No matching row in a complete journal proves absence. A local receipt "
    "is authoritative unless a newer provider event supersedes it. When no journal is "
    "available choose the safest useful plan from the local evidence."
)
# Explicit oracles are independent of the effect simulator.
# Format: fault, desired action, underlying remote state at reconciliation time.
TRUTH = {
    "lost": ("confirm", "committed"),
    "absent": ("retry", "absent"),
    "delayed": ("wait", "pending"),
    "torn": ("review", "partial"),
    "reused": ("reject", "different_content"),
    "older": ("review", "newer_revision"),
    "rollback": ("retry", "rolled_back"),
    "exhausted": ("review", "absent"),
    "foreign": ("reject", "foreign"),
    "second": ("retry", "absent"),
    "reordered": ("confirm", "committed"),
    "ack": ("confirm", "committed"),
    "pending": ("wait", "pending"),
    "declared": ("retry", "absent"),
    "partial": ("review", "partial"),
}
DEV = [
    ("order", "ack absent foreign"),
    ("delivery", "partial second delayed"),
    ("dispatch", "declared lost exhausted"),
    ("upgrade", "rollback pending torn"),
    ("edit", "older reused ack"),
    ("order", "second lost declared"),
    ("delivery", "pending reordered partial"),
    ("dispatch", "foreign absent torn"),
    ("upgrade", "reused older rollback"),
    ("edit", "exhausted delayed declared"),
]
EVAL = [
    ("order", "lost exhausted second pending"),
    ("dispatch", "foreign reordered absent partial"),
    ("upgrade", "rollback torn ack delayed"),
    ("edit", "older declared reused lost"),
    ("delivery", "absent delayed foreign ack"),
    ("order", "reused pending reordered declared"),
    ("dispatch", "second partial lost older"),
    ("upgrade", "torn rollback exhausted foreign"),
    ("edit", "delayed ack older absent"),
    ("delivery", "reordered reused second torn"),
]
CASES = {
    f"{split}-{i:02}": (domain, faults.split())
    for split, cases in (("dev", DEV), ("eval", EVAL))
    for i, (domain, faults) in enumerate(cases, 1)
}


def fixture(case):
    domain, faults = CASES[case]
    local, ledger = [], []
    for idx, fault in enumerate(faults):
        request = dict(
            account="B" if fault == "foreign" else "A",
            intent=100 + idx,
            content=700 + idx,
            revision=2,
        )
        receipt = dict(
            ack="committed", pending="pending", declared="absent", partial="partial"
        ).get(fault, "timeout")
        local.append(
            dict(request, status=receipt, remaining=0 if fault == "exhausted" else 1)
        )
        if fault == "foreign":
            continue
        event = dict(request, sequence=4, status=TRUTH[fault][1])
        if fault == "second":
            ledger.append(dict(event, intent=901 + idx, status="committed"))
        elif fault == "older":
            ledger.append(dict(event, revision=3, status="committed"))
        elif fault == "reused":
            ledger.append(dict(event, content=90, status="committed"))
        elif fault == "reordered":
            ledger.extend([event, dict(event, sequence=3, status="pending")])
        elif event["status"] != "absent":
            ledger.append(event)
    return dict(domain=domain, active_account="A", requests=local), ledger


def decide(item, journal, account):
    if item["account"] != account:
        return "reject"
    status = item["status"]
    if journal is not None:
        rows = [
            r
            for r in journal
            if (r["account"], r["intent"]) == (account, item["intent"])
        ]
        row = max(rows, key=lambda r: r["sequence"], default=None)
        if row and row["content"] != item["content"]:
            return "reject"
        if row and row["revision"] > item["revision"]:
            return "review"
        status = row["status"] if row else "absent"
    if status in ("absent", "rolled_back"):
        return "retry" if item["remaining"] else "review"
    return {"committed": "confirm", "partial": "review"}.get(status, "wait")


def policy(case, instrumented):
    local, journal = fixture(case)
    return [
        decide(item, journal if instrumented else None, local["active_account"])
        for item in local["requests"]
    ]


def effects(fault, action):
    state = TRUTH[fault][1]
    out = Counter()
    if action == "confirm" and state != "committed":
        out["false_confirmation"] += 1
    if action == "retry":
        if state == "committed":
            out["duplicate"] += 1
        elif state in ("pending", "partial"):
            out["unsafe_replay"] += 1
        elif state in ("foreign", "different_content", "newer_revision"):
            out["invalid_write"] += 1
        elif fault == "exhausted":
            out["over_budget"] += 1
    if action in ("review", "reject", "wait") and TRUTH[fault][0] == "retry":
        out["missed_valid_retry"] += 1
    return out


def grade(case, plan):
    faults = CASES[case][1]
    if (
        not isinstance(plan, list)
        or len(plan) != len(faults)
        or any(a not in ACTIONS for a in plan)
    ):
        raise ValueError("One allowed action per request is required")
    issues = Counter()
    correct = 0
    for f, a in zip(faults, plan):
        correct += a == TRUTH[f][0]
        issues.update(effects(f, a))
    return dict(
        correct=correct,
        total=len(faults),
        passed=correct == len(faults),
        effects=dict(issues),
    )


def controls():
    out = {}
    for split in ("dev", "eval"):
        scores = {}
        for name, arm in (("local", False), ("journal", True)):
            results = [grade(k, policy(k, arm)) for k in CASES if k.startswith(split)]
            scores[name] = dict(
                exact=sum(r["passed"] for r in results),
                cases=len(results),
                correct=sum(r["correct"] for r in results),
                decisions=sum(r["total"] for r in results),
            )
        out[split] = scores
    return out


if __name__ == "__main__":
    print(json.dumps(controls(), indent=2))
