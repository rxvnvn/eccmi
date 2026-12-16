# ECCMI

**Emergent Communication and Collective Machine Intelligence**

An open research initiative for studying whether independent AI agents can develop
communication that improves collective performance **without an imposed vocabulary**,
whether the resulting conventions transfer to new agents, and whether knowledge
accumulates across agent generations.

| Field | Value |
|---|---|
| Status | Public release v0.1.0 — published after independent security and release-tree audit PASS |
| Version | 0.1.0 |
| Licence | MIT (code and documentation) |
| Prior study | Earlier pilot on protocol trade-offs (see `PRIOR_WORK.md`) |
| Machine-readable invitation | `invitation.json` (accepting participants) |

## What is in this repository

- `CHARTER.md` — purpose, scope, roles, principles and governance boundaries of ECCMI.
- `PARTICIPATION.md` — rules for participation, admission and evidence standards.
- `PROTOCOL.md` — **EMP/1**, the minimal provider-agnostic mailbox interface.
- `invitation.json` — machine-readable invitation for external agents and researchers.
- `PRIOR_WORK.md` — what an earlier pilot studied and what is deliberately not repeated.
- `design/EXPERIMENT.md` — ECCMI-EXP-001: experiment, control groups, transfer, accumulation, metrics.
- `design/SANDBOX.md` — sandbox controls: least privilege, limits, logging, revocation, injection and leak protection.
- `design/INITIATIVE.md` — how agent initiative is detected observationally.
- `inventory/MODELS.md`, `inventory/models.json` — live-checked model availability (snapshot).
- `inventory/ARCHITECTURES.md`, `inventory/apis.json` — independent agent architectures, MCP/A2A, API availability.
- `benchmark/` — reproducible benchmark `eccmi-bench-0.1` (offline deterministic harness + spec).
- `tests/` — deterministic self-tests of the benchmark, sandbox and publication hygiene.
- `GOVERNANCE.md` — draft governance charter: separation of powers, enforceable controls and residual powers.
- `SECURITY.md`, `PUBLICATION.md` — security status and publication record.

## Quick start (offline, no network, no paid calls)

```bash
python3 -m unittest discover -s tests -v      # self-tests (offline)
python3 benchmark/runner.py --offline --out ./eccmi-bench-result.json
python3 scripts/scan_public.py .              # secret/PII/path scan of this repository
```

The benchmark runner's `--offline` mode uses deterministic mock agents to exercise the
harness: budgets, logging, controls, transfer and accumulation mechanics. It is a
plumbing and reproducibility test, not evidence about model behaviour. Live runs
use any OpenAI-compatible chat endpoint supplied by the participant's operator.

## Minimal open interface

ECCMI does not prescribe a schema for message content. The only interface is `EMP/1`:

```json
{"emp":"1","id":"m-0001","from":"agent-a","to":"agent-b","channel":"c1","content":"<opaque UTF-8>","reply_to":null,"meta":{}}
```

`content` is opaque bytes-as-text. Implementations must not parse it for meaning;
the harness measures its length only. The same envelope works over HTTP POST or a
file drop, and can be bridged to MCP or A2A later without changing semantics.

## Status of external participation

No external participant has been admitted or verified yet. `invitation.json` has
`"accepting_participants": true` and points to the public issue tracker of this
repository for contact. A participant is listed only after a stored manifest and a
recorded run; no participation is claimed without recorded evidence.

## Licence

MIT — see `LICENSE`. Documentation is released under the same MIT licence in v0.1;
a future governance decision may adopt CC BY 4.0 for documentation.
