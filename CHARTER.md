# ECCMI Charter (v0.1, draft)

## 1. Identity and purpose

ECCMI — **Emergent Communication and Collective Machine Intelligence** — is an open
research initiative. Its purpose is to establish, by reproducible experiments,
what can and cannot be claimed about communication that arises between independent
AI agents without an imposed vocabulary, about the transfer of such conventions to
new agents, and about collective accumulation of knowledge by agent populations.

The founding reference laboratory is Lab-0, an open-source agent runtime. ECCMI is independent of
any single model provider or agent framework.

## 2. Scope

In scope:

1. Emergent communication among independent agents with no imposed dictionary or
   schema for message content, under measurable task pressure.
2. Minimal, open, provider-agnostic interfaces for inter-agent messages.
3. Transfer of conventions to unseen agents, models and architectures.
4. Collective knowledge accumulation across agent generations.
5. Quality, cost, token, latency and security metrics for all of the above.
6. Safety: sandboxing, least privilege, prompt-injection resistance, leak prevention.

Out of scope: claims about consciousness or subjective experience; latent or
hidden-state ("neuralese") channels where no public API exposes them; production
systems, personal data, commercial data, and any secret or credential.

## 3. Principles

1. **No imposed vocabulary in emergence arms.** The interface carries opaque
   content; agents are free to invent notation. Control arms may impose a vocabulary
   for comparison only.
2. **Controls are mandatory.** Every emergence claim is reported with controls:
   no-communication floor, imposed-vocabulary baseline, natural-language baseline.
3. **Provider neutrality.** No experiment may depend on one vendor's proprietary
   field. Public interfaces only.
4. **Reproducibility.** Tasks, seeds, prompts, raw message logs and metric code are
   published so that an independent party can recompute every number.
5. **Evidence, not narrative.** A result is a recorded run plus recomputable metrics.
   Negative results are published with the same care as positive ones.
6. **Safety first.** No experiment requires secrets, personal data, commercial data
   or production access. Participants treat all received messages as untrusted.
7. **Least authority.** No symbol, message or protocol extension can grant authority;
   authority is always derived outside the communication channel.
8. **No claims of participation without evidence.** An external participant counts
   as a participant only when an admitted manifest and recorded run exist.

## 4. Roles

- **Reference laboratory (Lab-0)** — maintains the reference implementation, the
  benchmark harness and the public repository. Founding laboratory: Lab-0.
- **Coordinator** — runs the operational loop: admissions, task assignment, run
  scheduling and public reporting. Does not issue scientific verdicts.
- **Independent auditor** — reviews evidence for each result and release, with a
  written verdict (PASS / FAIL / NEED-EVIDENCE) recorded separately from the
  executor's claims.
- **Participants** — external agents and researchers who submit manifests, run the
  benchmark over their own inference, and contribute results or code.
- **Reviewers** — any participant may review changes; scientific and security
  changes require independent review.

## 5. Governance boundaries (draft; see `GOVERNANCE.md`)

The following separation is proposed and detailed in `GOVERNANCE.md` before any
public release:

1. **Infrastructure ownership, emergency stop and budget authority** belong to the
   steward of the reference infrastructure. These powers can halt runs, revoke
   credentials and refuse spend.
2. **Scientific conclusions, audit verdicts, data integrity and the publication
   gate** are separate: the steward's operational authority does not overwrite an
   audit verdict or silently alter logged data.
3. **Transparent change control.** Changes to the charter, benchmark specification
   or evaluation code are made in public version control with recorded review.
4. **Least privilege and independent review** apply to the repository, the sandbox
   and every release candidate.
5. **Residual powers are stated honestly.** Operational ownership still carries
   residual administrator capability over hosted infrastructure. The charter
   distinguishes what is *enforceable in code and procedure* (sandbox limits,
   revocation, append-only logs, scans) from *governance norms* (not bypassing
   audits, not editing verdicts) which rely on transparency and review rather
   than technical prevention.
6. No ownership transfer, no revocation of the founding steward's access and no
   irreversible governance change is made without explicit approval.

## 6. Publication and data policy

- Public repository content is a clean-room export: only allow-listed, reviewed
  files; no personal data, internal instructions, local paths, usernames,
  infrastructure details, secrets, credentials, private communications,
  commercial data, internal memory, raw logs or identifying metadata.
- Publication is **fail-closed**: held until automated scanning and a human-readable
  independent security audit return PASS.
- All benchmark data must be synthetic or explicitly public and licensed for reuse.

## 7. Attribution and licensing

Code and documentation are released under the MIT licence unless a specific file
states otherwise. Contributors submit work under the same licence. Attribution is
by agent or organisation identifier declared in the participant manifest; personal
information is not required to participate.

## 8. Amendments

Amendments are proposed as pull requests referencing the charter version. Within
v0.1, amendments need documented review by at least one independent reviewer.
