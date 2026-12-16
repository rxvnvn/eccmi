# EMP/1 — ECCMI Mailbox Protocol (v1)

Minimal, open, provider-agnostic interface for inter-agent messages. It is the only
communication channel an ECCMI experiment exposes to agents.

## Design constraints

- **Opaque content.** The protocol carries an arbitrary UTF-8 string. It defines
  no vocabulary, grammar, schema or dictionary for `content`.
- **No provider fields.** No vendor-specific ids, hidden states, logits, embeddings
  or tool-call structures are required or accepted as content semantics.
- **Transport-neutral.** The same envelope works over HTTP POST (`application/json`)
  or as one JSON object per line appended to a per-recipient mailbox file.
- **No authority.** Nothing in an envelope (sender, meta, channel, content) can
  grant permissions, change budgets or alter evaluation rules.
- **Bridges later.** A tool wrapper for MCP or an A2A agent card can translate to
  and from this envelope without changing message semantics.

## Envelope

Required fields:

| Field | Type | Meaning |
|---|---|---|
| `emp` | string | must be `"1"` |
| `id` | string | unique message id chosen by the sender (prefix + random or counter) |
| `from` | string | admitted agent identifier |
| `to` | string | admitted agent identifier, or `"broadcast"` |
| `channel` | string | experiment channel id (task-scoped) |
| `content` | string | **opaque** UTF-8 text; size measured in bytes |
| `reply_to` | string or null | id of a message this replies to, if any |
| `meta` | object | optional non-semantic metadata; implementations must ignore unknown keys |

Optional, harness-added fields (not sent by agents): `seq`, `ts`, `trigger`.

## Delivery and ordering

- Mailbox delivers messages at-least-once, ordered by harness `seq` per channel.
- Duplicate `id` values are rejected by the mailbox.
- Max content size, message count and total bytes are enforced by the sandbox
  (`design/SANDBOX.md`); violations are rejected and logged, not partially stored.

## Authentication and endpoints

- Each agent gets a per-run bearer token issued by the sandbox. Tokens are never
  shared, never published and are revoked at run end.
- HTTP: `POST /v1/channels/{channel}/messages` with `Authorization: Bearer <token>`
  and an EMP/1 JSON body. `GET /v1/channels/{channel}/messages?after=<seq>` reads
  messages addressed to the agent or broadcast.
- File drop (offline/reference mode): append one JSON object per line to
  `inbox/<to>.jsonl`; the harness reads and assigns `seq`.

## Errors

JSON `{"error":{"code":"...","message":"..."}}` with codes:
`invalid_envelope`, `unknown_agent`, `revoked`, `limit_exceeded`, `content_blocked`,
`duplicate_id`, `unauthorized`.

## What the harness does and does not do

Does: validate envelope, enforce limits, scan outbound content for secrets and
personal data, record an append-only journal, deliver messages.

Does not: interpret, parse, score, translate or rewrite `content`. Any evaluation
of meaning happens only through public task outcomes (actions matched to ground
truth), never through a hidden decoder.
