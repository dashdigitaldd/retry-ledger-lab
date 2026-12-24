# A late reply can erase a new draft

A host queues a reply and opens another thread. The first reply goes to the right person. When the receipt arrives, the app clears the new draft.

## Run the replay

Use Python 3.9 or later. The replay runs offline and needs no extra packages.

```sh
python3 -I -B draft_race.py
python3 -I -B -m unittest discover -s tests -p test_draft_race.py -v
```

## The draft needs its own version

| Rule | Cases passed | Wrong recipient | New edit lost |
| --- | ---: | ---: | ---: |
| Send and clear in the visible thread | 6 of 72 | 36 | 12 |
| Bind the send to the first thread | 24 of 72 | 0 | 48 |
| Bind the send and check the draft version | 72 of 72 | 0 | 0 |

The second rule always picks the right person. It still clears or replaces the draft in the first thread. The first rule can damage a different thread instead. The last two columns count distinct faults. They do not sum to the number of failed cases.

The third rule saves the account, space, thread and draft version with the approved reply. If the receipt goes missing, the client checks the journal. If a new draft exists when the channel refuses a send, the client keeps the old text in a separate recovery slot. A second callback leaves the same result.

## What the replay covers

Four screens can be visible at dispatch. The writer can stay in the thread, change threads, change spaces or change accounts. The channel can accept the send, refuse it or lose the receipt after acceptance. Writers can leave the field alone, type new words or retype the same words. The callback runs once or twice. Those choices give 72 cases per rule.

A case passes when the recipient, text, number of sends, drafts and recovery slot all match the expected state. Grader tests inject a duplicate, a missing send, altered text and damage to another thread.

The cases are synthetic. The replay assumes one approval and a reliable journal. It skips access checks, real networks, delivery providers and model calls. These counts say nothing about how often a real user would see the bug.
