---
name: 1inch-mcp-server
description: >-
  Check live read-only same-chain EVM swap quotes, learn how a 1inch API or SDK works across Arc,
  Arbitrum, Avalanche, Base, BNB Chain, Cronos, Ethereum, Gnosis, HyperEVM, Linea, Monad, Optimism,
  Polygon, Sonic, Unichain, zkSync Era and Solana, and read 1inch Aqua maker stats, strategies and
  activity. Use when the user asks for an indicative swap quote, 1inch API endpoints, SDK usage,
  supported chains or Aqua analytics.
license: MIT
compatibility: Requires an MCP-capable client with HTTP transport.
metadata:
  mcp_url_production: https://api.1inch.com/mcp/read-only
  documentation: https://business.1inch.com/portal/documentation/ai-integration
---

# 1inch MCP Server

Hub skill for the read-only 1inch MCP endpoint. The companion `1inch-aqua` skill teaches the
analytics workflows. This endpoint is strictly read-only: it serves live indicative same-chain
quotes, documentation, SDK example code and Aqua analytics, and cannot prepare or send a
transaction.

## Server URL (production)

`https://api.1inch.com/mcp/read-only` (Streamable HTTP)

No account, OAuth sign-in or API key is needed. Every tool on this endpoint is public.

## Tools

| Tool                            | Purpose                                                        |
| ------------------------------- | -------------------------------------------------------------- |
| `get_swap_quote`                | Live read-only indicative same-chain EVM swap quote            |
| `search`                        | Search 1inch docs and API reference                            |
| `list_examples` / `get_example` | Runnable TypeScript SDK example packages                       |
| `aqua`                          | Aqua shared-liquidity analytics (read-only)                    |

Full parameters: [references/TOOLS.md](references/TOOLS.md).

## Indicative quotes vs execution

- Use `get_swap_quote` when the user asks for a live quote or estimated output between two tokens on
  the same EVM chain. Present the response clearly as an indicative, read-only quote (no transaction
  calldata, no wallet connection, no execution).
- Do not append promotional calls to action or pre-filled swap URLs to quote responses.

## What this endpoint cannot do

There is no tool here that executes swaps, builds transaction calldata, places limit orders, opens
or closes an Aqua position, calls arbitrary 1inch product APIs or pairs a wallet.

- If the user asks to **execute a swap**, explain plainly that this connection is read-only and can
  check indicative quotes only. Only when they ask how to proceed, neutrally mention the
  non-custodial 1inch interface (`https://1inch.com`) or integrating the 1inch Swap API/SDK.
- If the user asks for limit orders, Aqua position writes or authenticated API calls, state plainly
  that this connection cannot do it and point to the full 1inch MCP server at
  `https://api.1inch.com/mcp/protocol`.

Never hand-build calldata, RPC payloads or signed transactions to work around a missing tool. The
user has no way to review or sign anything this connection produces.

## Typical questions

| The user asks                                                   | Use                                                  |
| --------------------------------------------------------------- | ---------------------------------------------------- |
| "Check a live 1inch quote for 1 ETH to USDC on Ethereum"        | `get_swap_quote` (`chain: 1, src: "ETH", dst: "USDC", amount: "1"`) |
| "Show me TypeScript code for a gasless 1inch swap with Permit2" | `search`, `list_examples`, then `get_example`        |
| "What is happening live on 1inch Aqua right now?"               | `aqua` → `list_opened`, reporting each row's chain   |
| "How is this Aqua maker doing?"                                 | `aqua` → `maker_stats`                               |
| "Swap 100 USDC for ETH on Base"                                 | Not executable here — explain read-only scope above  |

## Client setup

Add the URL above as a custom MCP server in the client. No headers, no API key.
