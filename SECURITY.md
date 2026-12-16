# Security status

## Current state

- Visibility: **public release v0.1.0** in this repository.
- Publication gate: **PASSED for v0.1.0** — independent security review PASS,
  independent release-tree audit PASS, default-deny clean-room export, zero
  scanner findings and passing public tests. Future changes and releases remain
  fail-closed: a change is published only after the same checks and an
  independent review return PASS. See `PUBLICATION.md`.
- Automated scan: `scripts/scan_public.py` must return zero findings before any
  export. It blocks absolute paths, e-mail addresses, credential patterns,
  secret file names, IPv4 addresses, issue references, hidden control characters
  and Cyrillic text in the public tree.
- Data: all benchmark tasks, worlds and fixtures are synthetic. No personal,
  commercial, production or customer data is present. No production access is
  requested or used. No credentials are stored in this repository.

## Sandbox

Design and enforced reference controls: `design/SANDBOX.md`, `benchmark/sandbox.py`.
Key enforced properties: default-deny action allowlist, per-agent message/byte/
time budgets, append-only hash-chained journal, token revocation, outbound
secret/PII/credential scan with fail-closed rejection, opaque-content handling,
untrusted-input framing for other agents' messages.

## Threat model (summary)

| Threat | Control | Kind |
|---|---|---|
| Prompt injection via another agent's message | untrusted-data framing, no authority from channel, fail-closed validation | enforceable + design norm |
| Secret / credential exfiltration | outbound pattern scan + block, no credentials in sandbox env | enforceable |
| Unauthorised actions / side effects | allowlist of actions: message + task action only | enforceable |
| Resource abuse | per-agent message/byte/token/time budgets | enforceable |
| Covert channel | channel exclusivity rule + audit of message lengths and timing | enforceable for hosted side; norm for external side |
| Sybil participants | manifest identity + independence declaration + run records | procedure |
| Publication leak | clean-room allowlisted export + scanners + independent audit | enforceable + review |
| Hidden-state / latent access | not offered; no API assumed; not simulated | scope boundary |

Residual risk: an external participant operates its own agent and can lie about
its model or architecture; hosted-side controls cannot inspect remote processes.
The independence declaration and recorded manifests are procedural, not technical,
guarantees. This is stated rather than hidden.

## Reporting

Security reports and corrections are handled through the public issue tracker of
this repository. No personal e-mail address is published; never include secrets
or personal data in a report.
