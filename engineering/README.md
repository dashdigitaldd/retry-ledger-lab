# Verify the critical task

Reconstruct a lost payment receipt and correct an invalid recovery plan. One purchase permits one effect. A new intent still permits a valid retry. Use a clean fixture. Test valid input, invalid input and a repeated run.

## Reproduce the check

From the project root, run `python3 -I -B engineering/verify.py` with Python 3.9 or later. The offline check reads `tests/test_journey.py`. Two in-memory changes must each break a source check. Inspect both markers in `engineering/checks.json` when the source moves.

## Verify the behavior separately

Use a fresh working copy and the project’s documented runtime. Install locked dependencies when available. Read the project guide and inspect this command before running it in a disposable environment.

```sh
python3 -I -B -m unittest discover -s tests -v
```

The command above is a starting point. Complete the user task at the top of this guide. Reproduce the mistake with synthetic data and inspect the final state after recovery. Record missing coverage. Keep customer data and credentials out of fixtures. Block duplicate writes, lost work and access across accounts. Require review for sensitive changes.

## Measure the result

Record the tested revision, successful attempts, total attempts, mistakes and recovery time. Keep simulated results separate from user observations. Compare the 95th percentile of operation time with the agreed budget. Preserve failed attempts and explain any changes to the budget.

For a deployment, verify the environment, serving revision and a safe user action. Identify the owner and last healthy release. Rehearse recovery in isolation. Keep publication, live operations and rollback subject to approval.
