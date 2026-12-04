# 1inch — ChatGPT plugin

A read-only ChatGPT plugin for checking live indicative same-chain EVM swap quotes, learning about
1inch APIs and SDKs and inspecting 1inch Aqua analytics. It is read-only by design: it cannot build
transaction calldata, connect a wallet or execute trades.

| | |
| --- | --- |
| Best for | Live read-only quotes, 1inch API/SDK guidance and Aqua analytics |
| Not for | Executing swaps, placing limit orders or opening and closing positions |
| Account | None required |

## What it can answer

- Live indicative same-chain swap quotes on EVM networks (no wallet address required).
- How a particular 1inch API or SDK works across supported EVM chains and Solana.
- Runnable TypeScript SDK example code for common integration flows.
- Aqua maker stats, open strategies, strategy activity and volume.

If you ask to execute a swap, place a limit order or change an Aqua position, it explains that this
plugin is read-only and cannot execute transactions. That is deliberate, not a limitation to work
around.

## Installing

This plugin is distributed as a package in this repository. To install it in ChatGPT:

1. Validate the manifests: `python3 validate-manifests.py` (needs `jsonschema`).
2. Create the ZIP: `cd chatgpt-plugin && zip -r ../1inch-plugin.zip .`
3. In ChatGPT, open **Plugins**, choose **Upload new or existing plugin**, and select the ZIP.

`plugin.json` must sit at the ZIP root, so run `zip` from inside this directory rather than from the
repository root.

For a personal or workspace custom connector, add the read-only 1inch MCP server URL and leave
authentication off.

## Submitting to the plugin directory

The review metadata the OpenAI directory asks for lives in `plugin.json` under
`extensions.com.openai`, so it travels with the ZIP:

| Field | Where | Notes |
| --- | --- | --- |
| Listing text and links | `interface` | `displayName` and `shortDescription` are capped at 30 characters for submission. |
| Five positive test cases | `review.test_cases.positive` | Each names the prompt, the tools it should trigger and the expected behavior. |
| Three negative test cases | `review.test_cases.negative` | Prompts the plugin must decline, with the scope it should state instead. |
| Commerce | `review.commerce` | `false`: the plugin sells nothing and takes no payment. |
| Release notes | `publication.release_notes` | What this package version changes. |

Test cases are read-only in the dashboard once imported, so edit them here and upload a new ZIP
rather than in the portal.

Two things are entered in the portal and cannot come from the ZIP:

- **Video walkthrough URL.** A recording that runs the test cases above. The portal keeps its own
  field for it under **Review information → Review details**.
- **Countries.** The availability list under **Countries and translations**.

If you add a `demo_recording_url` under `review` later, remember that omission preserves the value
already saved in the dashboard, so a recording entered there survives a new ZIP.

`validate-manifests.py` checks the schemas and the submission limits, so a package that would pass
upload but fail at submission fails locally instead:

```
$ python3 chatgpt-plugin/validate-manifests.py
OK   plugin.json
OK   plugin.json (submission fields)
OK   mcp.json
```

`check-review-cases.py` sends the tool calls each positive case declares to the live read-only
endpoint and asserts the fields the case promises come back. The directory requires every positive
case to be run before submission, and this is also how a case whose expected behavior names
something the server does not return gets caught before review:

```
$ python3 chatgpt-plugin/check-review-cases.py
Check a live same-chain swap quote
  OK   1 call(s), all expected fields present
...
```

## Layout

```
chatgpt-plugin/
  plugin.json              plugin manifest, listing metadata and review cases
  mcp.json                 the read-only MCP server connection
  validate-manifests.py    checks both files against their schemas and the submission limits
  check-review-cases.py    runs the positive review cases against the live endpoint
  assets/
    icon.png               square 256x256 composer icon
    logo.svg               listing logo
  skills/                  instructions the assistant follows for quotes, docs and Aqua questions
```

Skills live in `skills/`. They are self-contained rather than shared with the other plugins in this
repository, because those cover workflows this plugin cannot perform.
