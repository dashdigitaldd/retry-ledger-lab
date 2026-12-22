"""Minimal stdio MCP service for one synthetic case. Writes one validated answer."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger


def tools(arm):
    definitions = [
        ("inspect", "Read the recovery contract, local requests and active account."),
        ("submit", "Finalize exactly one ordered list of actions. Cannot be changed."),
    ]
    if arm == "journal":
        definitions.append(
            ("journal", "Read the complete provider journal for this exercise.")
        )
    out = []
    for name, desc in definitions:
        fields = {}
        if name == "submit":
            fields["plan"] = dict(
                type="array", items=dict(type="string", enum=list(ledger.ACTIONS))
            )
        schema = dict(type="object", properties=fields, additionalProperties=False)
        if fields:
            schema["required"] = list(fields)
        out.append(dict(name=name, description=desc, inputSchema=schema))
    return out


class Exercise:
    def __init__(self, case, arm):
        if case not in ledger.CASES or arm not in ("journal", "local"):
            raise ValueError("Invalid fixture")
        self.case, self.arm = case, arm
        self.log = []
        self.result = None

    def call(self, name, args):
        if len(self.log) >= 20 or self.result is not None or not isinstance(args, dict):
            raise ValueError()
        view, rows = ledger.fixture(self.case)
        if name == "inspect" and not args:
            self.log.append(name)
            return dict(rules=ledger.RULES, allowed=list(ledger.ACTIONS), **view)
        if "inspect" not in self.log:
            raise ValueError()
        if name == "journal" and self.arm == "journal" and not args:
            self.log.append(name)
            return dict(entries=rows)
        if name == "submit" and set(args) == {"plan"}:
            ledger.grade(self.case, args["plan"])
            self.log.append(name)
            self.result = dict(plan=args["plan"], calls=list(self.log))
            return {"saved": True}
        raise ValueError()

    def rpc(self, method, params):
        if method == "initialize":
            return dict(
                protocolVersion=params.get("protocolVersion", "2025-06-18"),
                capabilities={"tools": {}},
                serverInfo={"name": "recovery", "version": "1.0"},
            )
        if method == "ping":
            return {}
        if method == "tools/list":
            return dict(tools=tools(self.arm))
        if method in ("resources/list", "prompts/list", "resources/templates/list"):
            return {
                dict(
                    zip(
                        ("resources/list", "prompts/list", "resources/templates/list"),
                        ("resources", "prompts", "resourceTemplates"),
                    )
                )[method]: []
            }
        if method != "tools/call":
            raise KeyError()
        try:
            value = self.call(params["name"], params.get("arguments", {}))
            if params["name"] == "submit":
                with open("answer.json", "x", encoding="utf8") as dest:
                    json.dump(self.result, dest)
            return dict(content=[dict(type="text", text=json.dumps(value))])
        except (ValueError, TypeError, KeyError, OSError):
            return dict(
                isError=True,
                content=[
                    dict(
                        type="text",
                        text="Inspect first. Submit one valid action for each row, once.",
                    )
                ],
            )


def serve(case, arm):
    ex = Exercise(case, arm)
    for line in sys.stdin:
        if len(line) > 65536:
            continue
        try:
            event = json.loads(line)
            if not isinstance(event, dict) or "id" not in event:
                continue
            msg = dict(jsonrpc="2.0", id=event["id"])
            try:
                msg["result"] = ex.rpc(event["method"], event.get("params", {}))
            except (ValueError, KeyError, TypeError, AttributeError):
                msg["error"] = dict(code=-32601, message="Unsupported method")
            print(json.dumps(msg), flush=True)
        except (ValueError, RecursionError):
            continue


if __name__ == "__main__":
    serve(*sys.argv[1:])
