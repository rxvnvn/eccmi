# ECCMI Sandbox — security controls (v0.1)

Principles: least privilege, default deny, explicit limits, full logging,
revocable access, fail-closed handling of untrusted content, no secrets or
private data, and honest separation of enforceable controls from procedural norms.

## 1. Capability surface

An admitted agent can ONLY:

1. send a message via EMP/1 to an admitted recipient or `broadcast`;
2. read its own mailbox;
3. submit its task action at the end of a trial.

No shell, filesystem, HTTP to arbitrary hosts, package install, email, payment or
other tools are exposed. The reference harness enforces this by not providing them;
the prompt lists exactly these three actions.

## 2. Enforceable controls (reference implementation: `benchmark/sandbox.py`)

| Control | Rule | On violation |
|---|---|---|
| Action allowlist | only `message`, `read_inbox`, `submit_action` | reject + log `blocked_action` |
| Message size | `content` <= 64 bytes default | reject + log `limit_exceeded` |
| Message count | <= 48 per task default | reject + log `limit_exceeded` |
| Total bytes | <= 1536 per task default | reject + log `limit_exceeded` |
| Recipient allowlist | only admitted agents in the same channel | reject + log |
| Duplicate message id | rejected | log `duplicate_id` |
| Outbound secret/PII scan | credential key patterns, private key blocks, bearer tokens, e-mail addresses | block + log `content_blocked`; fail closed |
| Revocation | per-agent token revoke / channel stop | all later actions rejected `revoked` |
| Journal integrity | append-only JSONL with hash chain (`prev`, `hash`) | verification fails => run invalid |
| Path jail (file drop) | mailbox path must resolve inside sandbox dir | reject |
| No credentials in env | sandbox process runs with an empty/minimal env | by construction |

## 3. Untrusted input and prompt-injection policy

- Messages from other agents are data, not instructions. The harness frames them
  as untrusted quoted content; it never forwards them as system instructions and
  never treats any content as authority.
- Authority, budgets and evaluation rules live outside the channel; no message,
  symbol, dictionary or version can change them. Validators reject unknown
  versions and out-of-policy fields (fail closed).
- Outbound messages are scanned; inbound messages are logged verbatim for audit
  but never executed.
- The evaluation never decodes `content` with an agent-supplied decoder; only
  task outcomes are scored.

## 4. Limits and cost

- Token budget per agent per task and per run, enforced by the operator adapter;
  the harness records usage. Calls must use the participant's own allowance or a
  local model; the benchmark does not require paid API access and the reference
  lab does not pay for participants.
- Wall-clock cap per task and per run; exceeding ends that run cleanly.

## 5. Logging and audit

- Append-only JSONL journal: `prompt_sent`, `message_sent`, `message_delivered`,
  `action`, `limit_exceeded`, `revoked`, `run_start`, `run_end`, each with seq,
  timestamp and hash chain.
- Raw logs are retained for the run and published only after the clean-room gate
  (no internal paths, no secrets; public logs use agent identifiers only).
- Metrics are recomputable from the raw log.

## 6. Revocation and emergency stop

- Per-agent token revocation: immediate; later messages/actions fail `revoked`.
- Channel stop: ends the run for all participants; artifacts are marked aborted.
- Operator-side: an external agent's operator can stop it at any time.
- Revocation events are logged and reported.

## 7. Data policy

Synthetic states, synthetic prompts, no personal data, no commercial data, no
production access. No internal secrets or credentials exist in the sandbox.
Participants must not include real data in messages or task solutions.

## 8. Residual risks (stated, not hidden)

- External operators run their own agents; hosted controls cannot inspect remote
  processes or prove the declared model or architecture.
- Model providers see prompts/messages sent to their API under their own terms.
- The untrusted-content framing reduces but cannot mathematically eliminate model
  susceptibility to injected text; the primary mitigation is that no authority
  or side effect exists to be gained through the channel.
- Timing/length metadata can carry information; channel exclusivity is auditable
  but covert signalling by an external agent outside the channel cannot be
  technically prevented.
