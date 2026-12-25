# Does one failing example improve a repair?

Codex passed the withheld cases for all ten tasks in both conditions. Claude Code returned four scorable answers across four different tasks, with two in each condition. The other 16 attempts exited unsuccessfully, so Claude Code had no complete pair.

Each task starts with a faulty Boolean expression and a short requirement. The plain condition gets those two inputs and the output rules. The assisted condition also gets one failing input and the correct decision on it. This measures one piece of a coding harness. It cannot tell us how either client performs in a large repository.

## What we measured

We fixed the requirements, reference functions, inputs and run order before the first attempt. Both clients ran in separate temporary sessions with tools disabled and low reasoning effort. For each client, five tasks started with the example and five without. Each task ran once per condition. We changed conditions after the first ten attempts per client. The rows in the results file follow attempt order for each client.

Each reference function defines a truth table. We removed the first failing input in lexicographic order from **both** scores. A task passes the withheld check when the submitted expression matches every remaining row. Both conditions use the same 438 rows over ten tasks. Each original faulty expression misses at least one withheld row.

The score omits the disclosed input. We retained only per-row matches and run status, so the score cannot establish a complete repair. The tasks are now public. Future experiments need fresh cases.

## How to reproduce the score

Run these commands from the repository root with Python 3.12.

```sh
python3 -I -B -m unittest discover -s tests
python3 -I -B repair.py
```

The results file stores client, zero-based task number, condition (0 for plain, 1 for assisted) and a string of row matches. A 1 means the result agreed with the reference. A null means the client exited unsuccessfully. The scorer uses only complete pairs. A paired count of zero means the comparison is unavailable. The commands verify the controls and recalculate the totals from the recorded match strings. They do not rerun a model.

## What the tie tells us

Codex had ten ties and no difference to estimate on these tasks. The perfect plain score leaves no room to measure a gain. The four returned Claude Code expressions also passed their withheld rows. We did not establish why the other attempts exited. Neither result supports a claim that the example helped.

A stronger follow-up would test stateful repairs with delayed events and record scores for the original failing input separately. Freeze the new cases before any trial. Count missing pairs and report them beside the measured differences.
