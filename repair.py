"""Paired repair experiment. Only interpret small Boolean trees over declared names."""
import ast
import hashlib
import itertools
import json
from typing import NamedTuple


class Task(NamedTuple):
    names: str
    description: str
    broken: str
    reference: str


TASKS = (
    Task("current online cancelled cached forced",
         "Show a current, uncancelled result. Offline it requires a cache hit and forced refresh must be off.",
         "current and not cancelled and (online or cached or forced)",
         "current and not cancelled and (online or (cached and not forced))"),
    Task("reserved held paid expired vip",
         "Dispatch a paid order if reserved or VIP. A hold always blocks dispatch. Expiry voids only the reservation.",
         "paid and not held and not expired and (reserved or vip)",
         "paid and not held and (vip or (reserved and not expired))"),
    Task("draft signed stale pinned archived",
         "Display signed non-drafts unless archived. Stale items must also be pinned. A pin never overrides any other condition.",
         "signed and not draft and not archived and not stale or pinned",
         "signed and not draft and not archived and (not stale or pinned)"),
    Task("left right auto frozen muted",
         "When unfrozen and unmuted accept exactly one selected side, or let auto choose only when neither is selected.",
         "not frozen and not muted and (left or right or auto)",
         "not frozen and not muted and not (left and right) and (left or right or auto)"),
    Task("seen failed manual expired ready",
         "Start a ready job unless already seen. A seen job can restart after a failure or on manual request. Expired jobs require both exceptions even when unseen.",
         "ready and (not seen or failed or manual) and not expired",
         "ready and (not seen or failed or manual) and (not expired or (failed and manual))"),
    Task("dirty saved conflict local remote",
         "Offer a merge of local and remote copies on conflict. Without conflict, offer a merge only for dirty unsaved local edits with a remote copy.",
         "local and remote and dirty and (conflict or not saved)",
         "local and remote and (conflict or (dirty and not saved))"),
    Task("east west rain roof dark lights",
         "Open if either entrance works. Rain requires a roof and darkness requires lights. In both conditions together both entrances must work too.",
         "(east or west) and (not rain or roof) and (not dark or lights)",
         "(east or west) and (not rain or roof) and (not dark or lights) and (not rain or not dark or (east and west))"),
    Task("full waitlisted confirmed withdrawn late override",
         "Keep confirmed, non-withdrawn bookings. Full rooms exclude waitlisted bookings. Override waives lateness alone. Otherwise late bookings are excluded.",
         "confirmed and not withdrawn and (override or (not late and not (full and waitlisted)))",
         "confirmed and not withdrawn and (not late or override) and not (full and waitlisted)"),
    Task("empty clipped compact focused hovered pinned",
         "Show a hint for clipped or compact nonempty text on focus or hover. A pin replaces the interaction only for clipped text.",
         "not empty and (clipped or compact) and (focused or pinned)",
         "not empty and (clipped or compact) and (focused or hovered or (pinned and clipped))"),
    Task("primary backup synced local paused editing",
         "When not paused select a synced primary or a backup if primary is unavailable. Editing requires a local copy and never allows backup. An unsynced primary counts as unavailable.",
         "not paused and ((primary and synced and (local or not editing)) or (not primary and backup and not editing))",
         "not paused and ((primary and synced and (local or not editing)) or (backup and not editing))"),
)


def parse(text, names):
    if not isinstance(text, str) or len(text) > 512 or not text.isascii():
        raise ValueError("invalid expression")
    try:
        node = ast.parse(text.strip(), mode="eval").body
    except (SyntaxError, RecursionError) as exc:
        raise ValueError("invalid syntax") from exc
    if sum(1 for _ in ast.walk(node)) > 100:
        raise ValueError("oversize expression")

    def build(part):
        if isinstance(part, ast.Name) and part.id in names:
            return lambda row: row[part.id]
        if isinstance(part, ast.UnaryOp) and isinstance(part.op, ast.Not):
            child = build(part.operand)
            return lambda row: not child(row)
        if isinstance(part, ast.BoolOp) and isinstance(part.op, (ast.And, ast.Or)):
            fn = all if isinstance(part.op, ast.And) else any
            children = [build(item) for item in part.values]
            return lambda row: fn(f(row) for f in children)
        raise ValueError("unexpected operation")

    return build(node)


def split(task):
    names = task.names.split()
    target, faulty = [parse(expr, names) for expr in (task.reference, task.broken)]
    rows = [dict(zip(names, bits)) for bits in itertools.product((False, True), repeat=len(names))]
    witness = next(row for row in rows if target(row) != faulty(row))
    rows.remove(witness)
    return witness, rows, target


def prompt(task, assisted):
    base = ("Repair one Python Boolean expression. Return only the expression, at most 512 ASCII characters. "
            "Use just parentheses, and, or, not and the Boolean names below. Do not use tools.\n"
            f"Names: {task.names}\nRequirement: {task.description}\nBroken: {task.broken}")
    if assisted:
        row, _, target = split(task)
        base += "\nReproduced failure: " + json.dumps(row, sort_keys=True) + ". Expected " + str(target(row)) + "."
    return base


def grade(task, answer):
    _, rows, target = split(task)
    candidate = parse(answer, task.names.split())
    return "".join("1" if candidate(r) == target(r) else "0" for r in rows)


def fingerprint():
    return hashlib.sha256(json.dumps(TASKS).encode()).hexdigest()


def summary(rows):
    expected = {(c, i, a) for c in ("codex", "claude") for i in range(10) for a in (0, 1)}
    cells = {}
    for client, i, arm, bits in rows:
        expected.remove((client, i, arm))
        if bits is not None and (len(bits) != len(split(TASKS[i])[1]) or set(bits) - set("01")):
            raise ValueError("invalid score")
        cells[client, i, arm] = bits
    if expected:
        raise ValueError("missing attempts")
    result = {}
    for client in ("codex", "claude"):
        pairs = [(cells[client, i, 0], cells[client, i, 1]) for i in range(10)]
        complete = [(a, b) for a, b in pairs if a is not None and b is not None]
        passed = [("0" not in a, "0" not in b) for a, b in complete]
        result[client] = dict(paired=len(passed), plain=sum(a for a, _ in passed),
                              assisted=sum(b for _, b in passed), improved=passed.count((False, True)),
                              regressed=passed.count((True, False)),
                              unscored=sum(x is None for pair in pairs for x in pair))
    return result


if __name__ == "__main__":
    from pathlib import Path
    data = json.loads(Path(__file__).with_name("repair-results.json").read_text())
    if data["cases"] != fingerprint():
        raise ValueError("changed tasks")
    print(json.dumps(summary(data["rows"]), indent=2))
