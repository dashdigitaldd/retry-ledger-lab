"""An offline experiment with delayed replies. Every identifier is synthetic."""
from dataclasses import dataclass
from itertools import product
import json
from typing import NamedTuple


class Address(NamedTuple):
    account: int
    space: int
    thread: int


ORIGIN = Address(1, 1, 1)
DESTINATIONS = (
    ORIGIN,
    Address(1, 1, 2),
    Address(1, 2, 1),
    Address(2, 1, 1),
)
POLICIES = ("visible", "bound", "versioned")


@dataclass(frozen=True)
class Case:
    visible: Address
    outcome: str
    edit: str
    callbacks: int


def cases():
    # Same text can represent a new edit. A text comparison cannot detect that.
    for values in product(
        DESTINATIONS,
        ("accepted", "refused", "lost_receipt"),
        ("none", "different", "same"),
        (1, 2),
    ):
        yield Case(*values)


@dataclass(frozen=True)
class Draft:
    generation: int
    text: str


@dataclass(frozen=True)
class Approval:
    address: Address
    draft: Draft
    attempt: int


def run(case, policy):
    if policy not in POLICIES:
        raise ValueError("unknown policy")
    drafts = {target: Draft(1, "leave alone") for target in DESTINATIONS}
    drafts[ORIGIN] = Draft(1, "reply")
    ticket = Approval(ORIGIN, drafts[ORIGIN], 7)
    del drafts[ORIGIN]

    # The host changes screens before the queued send runs. The channel records
    # its effect by attempt, even if the client never receives the response.
    target = case.visible if policy == "visible" else ticket.address
    journal = {}
    if case.outcome != "refused":
        journal[ticket.attempt] = (target, ticket.draft.text)
    acknowledged = case.outcome == "accepted"

    # Back on the first screen, a person can type before the completion runs.
    if case.edit != "none":
        text = "next" if case.edit == "different" else "reply"
        drafts[ORIGIN] = Draft(2, text)
    before = drafts.copy()
    recovery = {}
    for _ in range(case.callbacks):
        confirmed = acknowledged
        if case.outcome == "lost_receipt":
            confirmed = ticket.attempt in journal
        current = drafts.get(target)
        if policy == "versioned" and current and current.generation > ticket.draft.generation:
            if not confirmed:
                recovery[ticket.attempt] = ticket.draft
            continue
        if confirmed:
            drafts.pop(target, None)
        else:
            drafts[target] = ticket.draft
    return before, drafts, list(journal.values()), recovery


def grade(case, result):
    before, after, deliveries, recovery = result
    expected = [] if case.outcome == "refused" else [(ORIGIN, "reply")]
    # Check the final effects against the user intent, independent of the policy.
    prior = {other: Draft(1, "leave alone") for other in DESTINATIONS if other != ORIGIN}
    if case.edit == "different":
        prior[ORIGIN] = Draft(2, "next")
    elif case.edit == "same":
        prior[ORIGIN] = Draft(2, "reply")
    wanted = dict(prior)
    separate = {}
    if not expected:
        if ORIGIN in wanted:
            separate[7] = Draft(1, "reply")
        else:
            wanted[ORIGIN] = Draft(1, "reply")
    return {
        "wrong_recipient": any(address != ORIGIN for address, _ in deliveries),
        "edit_lost": ORIGIN in prior and after.get(ORIGIN) != prior[ORIGIN],
        "passed": (before == prior and deliveries == expected
                   and after == wanted and recovery == separate),
    }


def score(policy):
    results = [grade(case, run(case, policy)) for case in cases()]
    totals = {key: sum(row[key] for row in results) for key in results[0]}
    return dict(total=len(results), **totals)


if __name__ == "__main__":
    print(json.dumps({p: score(p) for p in POLICIES}, indent=2))
