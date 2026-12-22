import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ledger
import tools_server


class Journey(unittest.TestCase):
    def test_lost_receipt(self):
        local = tools_server.Exercise("eval-01", "local")
        remote = tools_server.Exercise("eval-01", "journal")
        self.assertEqual(local.call("inspect", {}), remote.call("inspect", {}))
        self.assertRaises(ValueError, local.call, "journal", {})
        journal = remote.call("journal", {})["entries"]
        self.assertEqual(journal[0]["status"], "committed")
        guess = ["wait", "wait", "wait", "wait"]
        correct = ["confirm", "review", "retry", "wait"]
        local.call("submit", {"plan": guess})
        self.assertEqual(
            ledger.grade("eval-01", guess)["effects"], {"missed_valid_retry": 1}
        )
        remote.call("submit", {"plan": correct})
        self.assertTrue(ledger.grade("eval-01", remote.result["plan"])["passed"])
        self.assertRaises(ValueError, remote.call, "submit", {"plan": guess})

    def test_bad_input_then_retry_using_stdio(self):
        actions = ["confirm", "review", "retry", "wait"]
        reqs = [
            ("inspect", {}),
            ("journal", {}),
            ("submit", {"plan": []}),
            ("submit", {"plan": actions}),
            ("submit", {"plan": ["retry"] * 4}),
        ]
        messages = [
            json.dumps(
                dict(
                    jsonrpc="2.0",
                    id=n,
                    method="tools/call",
                    params={"name": name, "arguments": args},
                )
            )
            for n, (name, args) in enumerate(reqs)
        ]
        with tempfile.TemporaryDirectory() as folder:
            r = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(ROOT / "tools_server.py"),
                    "eval-01",
                    "journal",
                ],
                cwd=folder,
                input="\n".join(messages),
                capture_output=True,
                text=True,
                check=True,
                timeout=10,
            )
            results = [json.loads(line)["result"] for line in r.stdout.splitlines()]
            self.assertTrue(results[2]["isError"])
            self.assertTrue(results[4]["isError"])
            self.assertEqual(
                json.loads((Path(folder) / "answer.json").read_text())["plan"], actions
            )
