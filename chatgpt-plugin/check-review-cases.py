#!/usr/bin/env python3
"""Run the directory review test cases against the live read-only MCP endpoint.

Run before uploading:  python3 chatgpt-plugin/check-review-cases.py

The directory requires every positive test case to be run against the real server before
submission. This does that, mechanically: it sends the tool calls each case declares, then asserts
the fields the case promises are actually in the response. A case whose expected behavior names a
number the server does not return is the failure that gets a submission rejected, and it is not
visible from the manifest alone.

It talks to the network, so it is a separate run from `validate-manifests.py`.
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENDPOINT = json.loads((ROOT / "mcp.json").read_text())["mcpServers"]["1inch"]["url"]

# One entry per positive case in plugin.json, matched by its description. The calls are the tool
# calls the case says the assistant should make; `expect` is the evidence the case promises.
# `chain_follow` marks a case whose second call takes its arguments from the first response.
CASES = {
    "Explain what the MCP server can do": {
        "calls": [("search", {"query": "1inch MCP server tools available", "limit": 4, "include_body": False})],
        "expect": ["results", "/documentation/ai-integration/mcp-server"],
    },
    "Learn how to swap tokens with the SDK": {
        # A starter prompt, so the reviewer's click must reach real package source: search for the
        # guidance, list what exists, then read one file.
        "calls": [
            ("search", {"query": "1inch SDK swap tokens", "limit": 3, "include_body": False}),
            ("list_examples", {}),
            ("get_example", {"name": "@1inch-examples/intent-swap", "file": "src/evm/swap-erc20.ts"}),
        ],
        "expect": ["results", "examples", "count", "// File: src/evm/swap-erc20.ts", "createFusionSDK"],
    },
    "List open Aqua strategies": {
        "calls": [("aqua", {"action": "list_opened", "limit": 5})],
        "expect": ["items", "chainId", "maker", "app", "strategyHash"],
    },
    "Read aggregated maker stats": {
        "calls": [("aqua", {"action": "maker_stats", "address": "0x81052b5dbc242d9cfe8cdb5af1487ef14de381ce"})],
        "expect": ["liquidity", "shared", "pullable", "wallet", "usd", "strategies", "chains"],
    },
    "Follow one strategy from the open list into its activity": {
        "calls": [("aqua", {"action": "list_opened", "limit": 1})],
        "expect": ["items"],
        "chain_follow": True,
    },
}


def post(session_id: str | None, payload: dict) -> tuple[dict, str | None]:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if session_id:
        headers["mcp-session-id"] = session_id
    request = urllib.request.Request(ENDPOINT, json.dumps(payload).encode(), headers, method="POST")
    with urllib.request.urlopen(request, timeout=60) as response:
        returned_session = response.headers.get("mcp-session-id") or session_id
        body = response.read().decode()
    for line in body.splitlines():
        if line.startswith("data: "):
            return json.loads(line[6:]), returned_session
    raise RuntimeError(f"no data frame in response: {body[:200]}")


def call_tool(session_id: str, request_id: int, name: str, arguments: dict) -> str:
    payload = {"jsonrpc": "2.0", "id": request_id, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    reply, _ = post(session_id, payload)
    if "error" in reply:
        raise RuntimeError(f"{name}: {reply['error'].get('message')}")
    content = reply.get("result", {}).get("content") or []
    if not content:
        raise RuntimeError(f"{name}: empty content")
    return content[0]["text"]


def main() -> int:
    manifest = json.loads((ROOT / "plugin.json").read_text())
    declared = manifest["extensions"]["com.openai"]["review"]["test_cases"]["positive"]
    missing = [case["description"] for case in declared if case["description"] not in CASES]
    if missing:
        print(f"FAIL {len(missing)} positive case(s) have no runner entry:")
        for description in missing:
            print(f"  {description}")
        return 1

    _, session_id = post(None, {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "review-cases", "version": "1.0.0"}},
    })
    if not session_id:
        print("FAIL initialize returned no mcp-session-id")
        return 1
    print(f"endpoint {ENDPOINT}")

    failed = False
    for request_id, case in enumerate(declared, start=10):
        plan = CASES[case["description"]]
        print(f"\n{case['description']}")
        try:
            texts = [call_tool(session_id, request_id, name, arguments) for name, arguments in plan["calls"]]
        except Exception as exc:
            print(f"  FAIL {exc}")
            failed = True
            continue

        if plan.get("chain_follow"):
            first = json.loads(texts[0])
            item = first["items"][0]
            follow = {
                "action": "strategy_activity",
                "chainId": item["chainId"],
                "maker": item["maker"],
                "app": item["app"],
                "strategyHash": item["strategyHash"],
                "sort": "desc",
            }
            try:
                texts.append(call_tool(session_id, request_id + 100, "aqua", follow))
                plan = {**plan, "expect": ["items", "type", "time", "balanceChanges"]}
            except Exception as exc:
                print(f"  FAIL strategy_activity follow-up: {exc}")
                failed = True
                continue

        haystack = "\n".join(texts)
        absent = [token for token in plan["expect"] if token not in haystack]
        if absent:
            print(f"  FAIL missing from the response: {', '.join(absent)}")
            failed = True
        else:
            print(f"  OK   {len(texts)} call(s), all expected fields present")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
