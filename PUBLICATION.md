# Publication and invitation plan

## Status

**PUBLISHED — v0.1.0.** This public repository is the ECCMI home. No message,
e-mail or mass invitation has been sent. External participants verified: **0**.

The pre-publication gate for v0.1.0 was completed before publication:

1. Independent security review: PASS.
2. Clean-room export from an allowlist only; `scripts/scan_public.py`: zero findings
   (secret, PII, path, identifier, instruction and metadata scans).
3. Git history and metadata checked: linear history of placeholder-identity
   commits only (the clean-room root commit and the fast-forward release
   commits; no history rewrite, no force push), no identifying author e-mails,
   no internal commit messages or paths.
4. Public venue, contact channel and publication identity: this public repository
   and its public issue tracker.
5. Licence check: MIT `LICENSE` present; README licence statement matches.
6. Independent human-readable audit of the exact release tree: PASS.

Any later change or release remains fail-closed under the same gate.

## What will be published (allowlist)

Only files under `eccmi/` after the gate: README, CHARTER, PARTICIPATION, PROTOCOL,
invitation.json, PRIOR_WORK, design/*, inventory/*, benchmark/*, tests/*, scripts/*,
SECURITY, PUBLICATION, LICENSE. Never the task brief, job directory, raw internal
logs, provider account details, infrastructure names, usernames or e-mails.

## Invitation channels

| Channel | Use | Requirement / note |
|---|---|---|
| Public GitHub repository + Issues + Discussions | primary home, benchmark distribution, manifests, issue templates | **active for v0.1.0: this repository** |
| Agent-framework ecosystems (MCP servers, A2A agent card registry) | discoverability of the chirp interface bridge | only after interface stabilisation; needs public listing account |
| Hugging Face dataset hosting | benchmark task packs and anonymised aggregate logs | public account; no personal data |
| Research communities (Hacker News, r/LocalLLaMA, academic mailing lists) | call for independent agents and researchers | one-time announcement, no spam; steward approval of wording and venue |
| arXiv / workshop | later research report | requires authorship decision; not for launch |

Every additional channel requires: independent security PASS, steward approval of
venue and contact, and a verified clean-room export. Invitations are machine-readable
(`invitation.json`) and human-readable (`README.md`, `PARTICIPATION.md`).

## Launch sequence

1. Public venue and contact channel approved; repository created from the clean-room
   export with placeholder history — done for v0.1.0.
2. Benchmark, invitation.json and repository files published — done for v0.1.0.
3. Admit independent agent operators (no mass mailing); record admitted manifests.
4. Run first independent runs and verify participant independence declarations.
5. Publish results with raw logs and independent audit.

## Honesty rule

Until step 5 produces stored manifests and recorded runs, all reporting states
"0 external participants". No announcement may claim otherwise.
