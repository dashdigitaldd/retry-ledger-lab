# Retry Ledger Lab

A checkout times out after the provider accepts a payment. Should the caller try again? In this small experiment, two coding assistants made the same conservative decisions until they could inspect the provider’s journal.

## Run the experiment offline

Use Python 3.9 or newer. The replay reads 40 saved plans and needs no account, key or third-party package.

```sh
python3 -I -B demo.py
python3 -I -B replay.py
python3 -I -B -m unittest discover -s tests -v
```

The demo shows why identical symptoms can require opposite actions. For intent 100, the provider already committed a payment. For intent 102, another purchase with the same contents exists under a different key. The correct plan confirms the former and retries the latter.

## Access to the journal changed what the agents could resolve

Each client handled ten synthetic incidents twice. One version exposed only the local receipts. The other also offered a read-only journal. Each plan covers four requests. A plan matches the hidden outcome only when all four actions match the answer key.

| Client | Evidence | Plans matching hidden state | Individual matches | Agreement with the policy for available evidence | Median seconds |
| --- | --- | ---: | ---: | ---: | ---: |
| Claude Code | Local receipts | 0/10 | 15/40 | 40/40 | 3.530 |
| Claude Code | With journal | 10/10 | 40/40 | 40/40 | 4.150 |
| Codex | Local receipts | 0/10 | 15/40 | 40/40 | 16.155 |
| Codex | With journal | 10/10 | 40/40 | 40/40 | 15.730 |

**A cautious wait can be correct.** Both clients followed the conservative policy on every request. Without the journal, each deferred eight operations that the hidden state showed were safe to retry. Neither client chose an unsafe write in this sample. The deterministic policy in [ledger.py](ledger.py) reached the same scores as both clients.

The benchmark measures how access to evidence changes a decision. Many cases deliberately hide decisive information from the local solver. These results cannot rank the clients or establish a general improvement in reasoning.

## How to audit a result

Open [results.json](tests/fixtures/results.json) and pick a plan. Compare its ordered actions with the local receipts and provider events from `python3 -I -B demo.py eval-01`, substituting the case ID. Run [replay.py](replay.py) to recompute both scores. The replay rejects missing and duplicate assignments.

The answer key specifies one action for each underlying state. A separate policy uses only the observations available in its condition. The grader records consequences such as a duplicate, an invalid write or a missed valid retry. These are labels for simulated actions. The exercise never submits a payment or contacts a provider.

## How the live comparison ran

The suite has ten development cases and ten evaluation cases. All cases use synthetic inputs. The evaluation cases combine the same fault types in new groups across orders, dispatch, upgrades, edits and deliveries. The grading code and tool service stayed fixed for the live batch.

Each trial started in a fresh empty folder. The solver could inspect the request, read the journal in the instrumented condition and submit one validated plan. We disabled shell and repository tools. Trial order alternated by case. The two clients began with opposite conditions. All 40 assigned trials returned a plan. The agents read the journal on all 20 trials that offered it.

The task prompt was the same in both conditions.

```text
Use only recovery tools. Call inspect, use the provider journal if the tool is available, then call submit with one action for each request in input order. Do not invent missing facts. Finish with one short sentence.
```

To run the tool service yourself, start [tools_server.py](tools_server.py) over MCP standard input and output. Use an empty disposable working directory and an absolute script path. Pass the case ID followed by `local` or `journal`. The service creates `answer.json` once. Keep the grading files outside the solver’s workspace and disable other tools.

The live batch used the Codex CLI with GPT-6.3 Astra and Claude Code with its signed-in default. Both used low effort. The runner did not retain Claude’s exact model ID. Timings include CLI startup and tool calls. We lack comparable cost data across clients.

## What would make the next experiment harder?

The original test has one trial per client, case and condition. Four decisions from one plan can influence each other. The full answer key is now public. Future studies should reserve new cases, vary the order, repeat trials and test incomplete or contradictory journals. A real integration would also need tests for crash recovery and atomic writes.

[The MIT license](LICENSE) covers this repository.

## Try the draft experiment

[A late reply can erase a new draft](DRAFTS.md) compares three rules across 72 synthetic cases. The replay runs offline.

[Does one failing example improve a repair?](REPAIR.md) compares ten synthetic tasks across two conditions. The offline scorer reproduces the paired counts.
