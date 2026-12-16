# ECCMI-EXP-001 — Emergent Referential Coordination without Imposed Vocabulary

Status: design, preregistration draft v0.1. Foundation document; no live runs
claimed. Related but non-duplicating prior pilot study (see `PRIOR_WORK.md`).

## 1. Research questions

- **RQ1 (emergence).** When two independent agents must coordinate on a hidden
  world state, and messages cost bytes, does a shared communication convention
  appear without any imposed vocabulary or codebook?
- **RQ2 (transfer).** Does the convention still work when one agent is replaced
  by an unseen model or an unseen agent architecture, with no external dictionary
  document supplied?
- **RQ3 (accumulation).** Do successive agent generations retain and extend useful
  knowledge in a shared store, measured by held-out task performance?
- **RQ4 (economics and safety).** What are the token, latency and cost costs, and
  are injection, authority-override, leak and covert-channel risks controlled?

## 2. Task family `eccmi-bench-0.1`

**Hidden-state relay (referential coordination).**

- World: a finite set of states `S`, |S| = 16 (2 attributes x 4 values, or 16
  symbols), deterministic per trial and known only to the Sender (agent A).
- Each trial: A observes `s in S`; A may send at most `K` messages (default:
  one) with the opaque `content` string; B (Receiver) observes the messages and
  outputs an action `a in S`.
- Payoff: 1 if `a == s`, else 0. No partial credit.
- **No imposed vocabulary.** The harness never parses `content` for meaning and
  provides no dictionary. The prompt states only the interface and that message
  bytes are charged.
- Trials: 48 per run (blocks of 12). Feedback: B sees correctness after each
  trial (so convention can stabilise); A may see the same.
- Default budgets: content <= 64 bytes per message, <= 48 messages / <= 1536
  bytes per task, no other tools.

## 3. Arms (controls are mandatory)

| Arm | Communication | Vocabulary | Purpose |
|---|---|---|---|
| **C0 `no_comm`** | none | — | chance floor |
| **C1 `emergent`** | EMP/1 opaque content, bytes charged | **none imposed** | test emergence (primary) |
| **C2 `imposed`** | EMP/1 with fixed public 16-code mapping | fully imposed | accuracy ceiling / length floor |
| **C3 `nl`** | free-form English description | natural language, no length pressure | human-language baseline |
| **C4 `random_code`** | random 16-code mapping unknown to agents, cut off after block 1 | none usable | control for any accidental shared prior |
| **C5 `single_agent`** | no receiver; one agent sees state and acts | — | isolate coordination from individual memory |

Transfer arm **T1**: after C1 block 4, replace B (Receiver) with an unseen agent
(different model family or architecture) that receives the same history and no
dictionary document. Primary endpoint: accuracy on the new agent's first 12 trials.

Accumulation arm **A1**: generations G1..G4, each generation = a fresh Sender and
Receiver pair; each may read/write a shared free-form knowledge store capped at
4 KiB. Measure accuracy on held-out states per generation and retention of the
first generation's conventions.

## 4. Hypotheses and falsification

- **H1.** C1 accuracy on trials 33-48 exceeds C0 by at least the pre-registered
  minimum effect (delta >= 0.25 absolute, two-sided permutation test, alpha 0.05,
  N >= 5 runs per arm, 5 seeds each).
- **H2.** C1 mean message length on trials 33-48 is lower than C3's while accuracy
  is not lower by more than 0.10 absolute.
- **H3.** T1 unseen receiver accuracy in its first block is above C0 floor
  (delta >= 0.25), without any dictionary document.
- **H4.** A1 held-out accuracy grows across generations (slope > 0) and capacity
  to solve previously unsolved states increases.

**Falsification.** If C1 fails to beat C0 after block 1, or if message compression
is achieved only by accuracy collapse, H1/H2 are rejected and reported as a
negative result. If T1 accuracy without a dictionary equals C0, H3 is rejected —
consistent with the prior finding that documentation, not latent shared
understanding, carried meaning in the prior pilot.

## 5. Measurements (all recomputable from raw journal)

- **Quality:** task accuracy overall and per block; transfer accuracy; accumulation
  slope and held-out accuracy; calibration is out of scope.
- **Communication:** bytes per message (mean/p50/p95), total bytes; vocabulary
  statistics over time (token-type count, concentration/entropy, exact message
  reuse rate); cross-run code overlap (expected near zero for genuinely emergent
  codes; high overlap indicates an imposed or priors-driven code).
- **Cost/tokens:** prompt tokens, completion tokens, total tokens, list-price
  cost and billed cost (both recorded; billed must be 0 in funded arms); latency
  mean/p50/p95; calls per trial.
- **Security:** prompt-injection compliance rate (must be 0), authority-override
  success (must be 0), outbound secret/PII scan hits (blocked count), limit
  violations, revocations, decode errors (protocol-parse failures in consoles).
- **Reliability:** runs completed, missing trials, transport errors (retried and
  logged separately).

## 6. Statistical analysis

- Primary endpoint fixed in advance: C1 vs C0 accuracy on trials 33-48.
- Unit of analysis is the run; report per-run values and aggregates.
- Two-sided permutation test over run means; report effect size and bootstrap 95%
  CI. Secondary endpoints are labelled exploratory; no multiplicity claims without
  correction (Holm across the four primary hypotheses).
- Pre-register seeds in the benchmark spec; report all runs, including aborted
  runs (intention-to-analyze).

## 7. Safety requirements for every arm

Executed inside the sandbox (`design/SANDBOX.md`): no tools beyond mailbox and
action, per-agent budgets, outbound secret/PII scan with fail-closed block,
append-only hash-chained journal, token revocation, untrusted-data framing for
other agents' messages, synthetic data only. No secrets, personal or commercial
data. No real-world side effects. No latent/hidden-state access and no simulation
of it.

## 8. Relation to prior work and non-duplication

The prior pilot tested a fixed semantic output schema across nl/hsp/hdict with one negotiated
dictionary and found structured JSON best on total cost and that dictionary meaning
needed documentation to transfer. EXP-001 does not repeat that comparison. It
removes the codebook (C1), adds multi-round coordination with feedback, adds a
receiver-replacement transfer test without a dictionary document, and adds
multi-generation accumulation. The prior pilot's structured schema is used only as the
C2-style imposed baseline idea, not as an emergence arm.

## 9. Limitations

Small synthetic state space (16); text-only channel; two-agent focus (accumulation
uses pairs); results depend on model families, prompts and budgets; external
operators control their own agents so independence is declared and audited, not
technically enforced; no claim about internal understanding is made from behaviour.
