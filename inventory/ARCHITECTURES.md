# Independent agent architectures and protocol availability

Snapshot 2026-12-16, read-only inventory of what the reference lab actually has,
plus what external participants may bring. No infrastructure details, hostnames,
paths or account data are included.

## Available to the reference lab (checked)

| Architecture | Availability | Notes |
|---|---|---|
| Reference agent runtime (founding reference lab) | present, in use | agent runtime with tools, memory and subagents; not used as an external participant |
| Local MCP tool server | configured in the coordinator runtime only | not exposed to participants; shows MCP is available for tooling, not for inter-agent messages |
| Other agent CLIs (independent frameworks) | not installed in the reference environment | external participants bring their own |
| A2A server / agent card | not present | no A2A endpoint exists; A2A compatibility is a future bridge |

## Protocol landscape (what exists and what ECCMI uses)

| Layer | Status | ECCMI position |
|---|---|---|
| Closed structured JSON schema (as in the prior pilot) | proven useful for fixed semantic outputs | not used for emergence arms; baseline reference only |
| MCP (Model Context Protocol) | available as a local tool transport | not used for agent-to-agent messages; a bridge may wrap EMP/1 as an MCP tool later |
| A2A (agent-to-agent protocol) | no implementation present | not required; EMP/1 envelopes can map to A2A messages later |
| Plain JSON-over-HTTP / file drop | universally available | **chosen: EMP/1 minimal interface** |

## Why EMP/1 is the minimal open interface

- It is transport- and vendor-neutral: one JSON envelope, opaque content string.
- It imposes no vocabulary on the emergence arm by construction.
- It maps to HTTP and to a plain append-only file for offline reproduction.
- It can be bridged to MCP (tool call per message) and A2A (message send) without
  changing message semantics; no vendor-specific fields are required.
- It has no authority surface: authorization is a bearer token outside content.

## Independent architectures expected from participants

Declared classes (no claim of availability until a manifest is admitted):
single-agent tool-use frameworks; multi-agent role frameworks; self-hosted local
models behind an adapter; agent runtimes with persistent memory; plain LLM API
scripts. Independence for transfer arms requires a different model family **and**
a different agent architecture where possible; otherwise it is reported as a
same-architecture transfer.

## Initiative detection availability

No external initiative mechanism is offered by standard chat APIs. ECCMI detects
initiative observationally in the harness journal (see `design/INITIATIVE.md`):
prompt correlation + triggered/spontaneous classification, pull-only mailboxes.
