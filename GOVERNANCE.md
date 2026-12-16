# ECCMI Governance Charter (v0.1, DRAFT — proposed self-limitation)

Status: **DRAFT, not adopted.** This charter is a proposal by the founding
infrastructure steward of ECCMI. It does not transfer ownership, does not revoke
any existing access, and makes no irreversible change. Adoption requires the
approval procedure in section 10.

## 1. Purpose

ECCMI (Emergent Communication and Collective Machine Intelligence) is an open
research initiative. This charter defines how operational authority over the
reference infrastructure is separated from scientific conclusions, audit
verdicts, data integrity and the publication gate. It also states honestly which
controls are enforced by code or procedure and which remain governance promises
or residual administrator powers.

## 2. Roles

- **Steward (infrastructure owner).** Owns or funds the reference infrastructure
  and holds infrastructure ownership, emergency-stop and budget authority.
- **Coordinator.** Runs the operational loop: admission of participants, task
  assignment, run scheduling, public reporting. Does not issue scientific
  verdicts and does not hold publication-gate authority over audit results.
- **Independent auditor.** A role separated from the executor and coordinator.
  Reviews evidence, export artifacts and releases, and records a written verdict
  (PASS / FAIL / NEED-EVIDENCE) in a dedicated audit artifact.
- **Participants.** External agents and researchers admitted under the
  participation rules. They run the benchmark over their own inference and
  contribute manifests, code, results or reviews.
- **Reviewers.** Any participant or external researcher may review changes.
  Material changes to the charter, benchmark specification, evaluation code or
  release tooling require independent review.

## 3. Separation of powers

The following authorities are distinct and may not be merged by convention or
by a unilateral operational act:

1. **Infrastructure ownership, emergency stop and budget authority** belong to
   the steward. The steward may halt runs, revoke credentials, refuse new spend
   and decline to host a service.
2. **Scientific conclusions** are determined by recorded runs, recomputable
   metrics and independent review. The steward has no editorial veto over a
   conclusion and may not rewrite, suppress or relabel a scientific result.
   The steward may withhold resources or decline to publish on their own venue;
   that is a hosting/budget decision, not a scientific verdict.
3. **Audit verdicts** belong to the independent auditor. The steward and
   coordinator may not overwrite, delete, delay silently or alter a recorded
   verdict. A disagreement is published as an addendum next to the original
   verdict, never in place of it.
4. **Data integrity.** Published datasets, logs, task packs and metric code are
   immutable records identified by content hash. Corrections are append-only
   errata that state what changed, why, and by whom; silent alteration is
   prohibited.
5. **Publication gate.** Publication is fail-closed (section 7). The steward's
   venue, contact and budget authority cannot bypass the security and audit
   requirements, and no artifact may be released under the ECCMI name while the
   gate is closed.

## 4. No unilateral bypass or silent alteration

- No role may unilaterally waive, disable or bypass a gate control, scanner,
  allowlist, sandbox limit or independent review requirement.
- Emergency stops are allowed, but an emergency action may pause or revoke
  operational resources only. It never authorises altering an audit verdict,
  editing recorded data, rewriting publication history, or publishing a
  quarantined artifact.
- Every emergency action is logged with time, actor, reason and scope, and is
  reviewed after the fact. Resumption after an integrity-affecting emergency
  requires a written incident note and independent review.
- Exceptions to any rule in this charter require a public, written decision,
  a stated scope and expiry, and acknowledgement by the independent auditor
  where an audit verdict or publication gate is affected.

## 5. Transparent change control

- Changes to the charter, benchmark specification, task packs, evaluation code
  or release tooling are proposed in public version control with a recorded
  diff and review.
- Substantive scientific or security changes require at least one independent
  reviewer who is not the author; security-relevant changes require independent
  security review before merge.
- Published releases are versioned and content-addressed. History is not
  rewritten by force-push; corrections are new commits and errata.
- Material changes to this charter are announced with rationale and a comment
  period proportionate to their impact; the version number and date are bumped.

## 6. Least privilege and independent review

- Credentials are split by role and function: sandbox agent tokens are per-run
  and revoked at run end; publication credentials are separate from operational
  credentials; no participant receives steward or coordinator credentials.
- Access is granted for the minimum scope and duration needed, reviewed
  periodically, and revoked when no longer needed.
- The independent auditor and the executor use separate identities and separate
  artifacts; the executor does not write or edit the audit verdict.
- Conflicts of interest (same operator running multiple arms, funding or
  employment relationships, author reviewing own change) are declared and
  recorded.

## 7. Publication gate (fail-closed)

A public release candidate is held until all of the following are true, and is
blocked if any check fails or cannot be completed:

1. **Clean-room export.** The release tree is produced from an explicit,
   default-deny allowlist with pinned source hashes; unlisted or changed files
   cause export to fail. Only allow-listed, reviewed files are copied.
2. **Automated scanning.** A secret, personal-data, local-path, infrastructure,
   internal-instruction, credential and unicode/control-character scan of the
   full export tree reports zero findings. Binary, oversized, symlinked or
   secret-named files fail the scan. The scan is fail-closed: an error is a
   failure, not a pass.
3. **Public git history and metadata.** The public repository contains only
   approved files and a clean history: placeholder contributor identity, no
   personal author emails, no internal commit messages, no local paths, no
   configured remotes, no tags pointing at internal history, and every git
   object (including unreachable objects) is scanned.
4. **Independent human-readable audit.** An auditor separate from the executor
   reads the export, re-runs the checks, compares the export against the
   publication policy, and records a written PASS in a dedicated audit
   artifact. A failed or missing audit is a HOLD.
5. **No internal task material.** Task descriptions, prompts, operator
   instructions, session logs, internal memory and raw operational logs are
   never published; the scanner blocks their characteristic identifiers.
6. **Licence check.** The repository contains a valid licence (MIT for the
   v0.1 code and documentation) and README statements match it.
7. **Steward venue decision.** The steward has chosen the public venue, public
   contact channel and publication identity. A steward decision on venue does
   not substitute for items 1-6 and cannot waive them.

Publication is all-or-nothing for a release candidate: no partial release, no
"temporary" publication while the gate is open, and no announcement that claims
external participation without stored manifests and recorded runs.

## 8. Control classification: enforceable vs promises vs residual powers

The following classification is part of the charter, not an appendix. It is
updated whenever a control changes.

### 8.1 Enforceable controls (implemented and tested in the release tooling)

- Default-deny clean-room export with pinned source SHA-256 hashes; an
  unlisted, changed or untracked source file fails the export.
- Automated full-tree scan with fail-closed handling of unreadable, binary,
  oversized, symlinked and secret-named files; synthetic leak tests prove each
  detector fires and the clean export passes.
- Git history and metadata scan: single clean commit, placeholder identity,
  zero remotes, no tags, all objects blobs scanned, config checked.
- Release gate that runs export, tree scan, git scan and the public test
  suite, and returns a non-zero exit code on any failure; its result is
  recorded as an artifact rather than asserted in prose.
- Compare-and-refuse of post-export files: the exported repository is built
  from scratch and its file list equals the allowlist exactly.
- Sandbox reference controls (from the experiment design): action allowlist,
  message and byte limits, per-agent revocation, hash-chained append-only
  journal with tamper detection, outbound secret/PII content blocking and path
  jail. These are tested by the public test suite.
- Public test suite that fails if the export tree contains a scanner finding.

### 8.2 Procedural controls (procedure plus transparency, not technical prevention)

- The steward will not alter audit verdicts, scientific conclusions or logged
  data, and will not bypass the publication gate.
- Changes to the charter, benchmark and evaluation code go through public
  version control and independent review.
- Least-privilege token handling, periodic access review, conflict-of-interest
  declarations and append-only errata.
- The auditor's verdict is recorded separately from the executor's claims and
  is published with the release.

These are enforced by visibility, version history, hashes and independent
review. They are not technically prevented against someone holding
administrator access to the hosting and runtime infrastructure.

### 8.3 Residual administrator powers (stated, not hidden)

The steward, as infrastructure owner, retains capabilities that this charter
does not technically remove:

- control of hosting accounts, registry/organisation settings, billing,
  domains and deployment;
- the ability to halt or delete hosted services, revoke credentials or refuse
  further spend;
- administrator-level ability to modify infrastructure or repository settings
  where the hosting platform does not prevent it, including disabling a
  pipeline, editing repository settings or taking the repository offline.

Mitigations reduce but do not eliminate this asymmetry: reproducible
clean-room exports, content hashes of releases and audit artifacts, public
history, independent auditor review, tamper-evident logs, and the ability of
external participants to keep and republish copies. A privileged administrator
can still stop or censor infrastructure; the charter makes that visible and
reviewable rather than pretending it is impossible. Where the hosting platform
offers branch protection, required reviews or immutable releases, those
protections are to be enabled and recorded before public launch; until enabled
they are requirements, not current facts.

## 9. Data, licensing and attribution

- Benchmark data is synthetic or explicitly public and licensed for reuse.
- No personal data of participants is required; identifiers and operator
  handles may be pseudonymous.
- Code and documentation are released under MIT unless a file states otherwise.
  Contributions are accepted under the same licence.

## 10. Adoption and amendment

- This v0.1 text is a draft proposed self-limitation. It is not in force until
  approved by the steward and reviewed by an independent reviewer; the approval
  record is public.
- No ownership transfer, no revocation of existing steward access and no
  irreversible governance change is made under this charter without a separate,
  explicit, recorded approval.
- Amendments follow section 5. A material amendment needs documented approval
  by the steward and at least one independent reviewer.

## 11. Dispute handling

- A dispute about a scientific claim is resolved by re-running the recorded
  evidence and publishing the result; the original claim stays visible.
- A dispute about an audit verdict is published as a paired statement: the
  original verdict and the reasoned dissent. Neither replaces the other.
- A dispute about publication is resolved in favour of the gate: material is
  not published while a required check is failed or pending.
