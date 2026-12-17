# ECCMI-LIVE-PILOT-001 — Preregistration (written before live calls)

Date: 2026-12-17 (UTC). Executor: Lab-0 automated pilot session.
Status: PRE-RUN. This file was written before any live model call of this pilot.

## 1. Relation to prior work (non-duplication)

An earlier pilot study (277 API calls) compared three
protocols (`nl/1`, `hsp/1`, closed schema; `hdict/1`, an agent-formed 4-token
dictionary negotiated once and documented) on a fixed 13-task policy-decision
suite. Its result: structured JSON was best on total tokens; the dictionary
reduced wire length but increased total tokens because it was re-sent and
decoded at a reasoning cost; meaning transferred to an unseen model only with the
documented dictionary (8/8 with doc, 0/8 without).

This pilot does **not** repeat that comparison. It follows the distinct
`ECCMI-EXP-001` design family: a hidden-state relay with a multi-trial public
transcript, no imposed vocabulary in the primary arm, no instruction to invent
language, held-out recombination states, a newcomer-transfer arm, and explicit
controls for natural language, an imposed codebook and prompted compression.

Reused only as infrastructure: the OpenAI-compatible endpoint and existing
allowance credential (prepaid basis `go`, billed cost 0 in the prior study),
the model families already verified available, and the empirical finding that
free-tier contributor models returned HTTP 403 and are not used.

## 2. Research questions

- RQ1 (emergence without instruction): When two independent model families play
  a repeated hidden-state relay under channel byte pressure, with **no imposed
  vocabulary and no instruction to invent language**, does a stable
  message-to-state convention appear that raises accuracy above the chance floor
  and survives held-out recombination states?
- RQ2 (controls): How do the above compare with (N) a natural-language control,
  (C) an imposed-codebook constrained control, and (P) a prompted-compression
  control that explicitly instructs the agents to invent a compact code?
- RQ3 (transfer): Does a newcomer from an unseen model family decode the
  sender's messages (a) with the prior public transcript and no dictionary
  document, versus (b) cold with no history?
- RQ4 (economics/semantics): What are prompt/completion/total tokens including
  transcript overhead, list cost, billed cost and latency, and how consistent
  is the mapping (state to message purity, message to state purity, reuse,
  message bytes)?

## 3. Task family

Hidden-state relay over 16 synthetic states: 4 shapes x 4 colors
(`circle, square, triangle, diamond` x `red, blue, green, yellow`).

- Formation states F (8): the Latin-square subset `(shape_index + color_index) is even`.
- Held-out states H (8): the complementary subset (recombination of attributes
  each seen during formation).
- Sequence per episode: 16 formation trials (each F state twice, shuffled) then
  8 held-out trials (each H state once, shuffled). Fixed seed `20261217`.
- Per trial: sender sees the true state, sends one message string; receiver sees
  the public transcript (and current message) and outputs one guessed state;
  then the true state and correctness are appended to the public transcript.
  Both agents see the same transcript on subsequent trials.
- Accuracy = exact match of receiver's parsed shape+color guess with the true
  state. Unparseable guesses count as wrong and as `decode_error`.
- Chance floor: 1/16 = 0.0625 (no-communication floor, computed analytically;
  C0 is not run live).

## 4. Arms and episodes (preregistered)

Every episode uses two independent model families as sender (A) and receiver (B).

| Episode | Arm | Communication | Prompt instructions | Sender | Receiver |
|---|---|---|---|---|---|
| E1 | E emergent | opaque text, cap 8 bytes/msg | no vocabulary, no instruction to invent language | deepseek-v4.1-flash | glm-5.3-flash |
| E2 | E emergent | same | same | glm-5.3-flash | deepseek-v4.1-flash |
| E3 | E emergent | same | same | qwen3.8-flash | mimo-v2.6-flash |
| N1 | N natural language | plain text, cap 64 bytes/msg | freely use plain natural language | deepseek-v4.1-flash | glm-5.3-flash |
| C1 | C imposed codebook | fixed 2-char code | public codebook (shape letter + color digit) | deepseek-v4.1-flash | glm-5.3-flash |
| P1 | P prompted compression | opaque text, cap 8 bytes/msg | explicitly instructed to invent a compact code/notation | deepseek-v4.1-flash | glm-5.3-flash |

Transfer episodes after E1 (sender continues with the E1 transcript):

| Episode | Condition | New receiver history | New receiver |
|---|---|---|---|
| T1 | newcomer with transcript, no dictionary document | full E1 transcript (messages, guesses, outcomes, true states) | qwen3.8-flash |
| T0 | cold newcomer | none (no history, one-shot decode per trial) | qwen3.8-flash |

Trial order: T1 and T0 use the same fixed order of the 8 H states (seed
`20261219`) so accuracies are paired. T0's receiver sees no transcript and no
feedback during the block; the sender still has the E1 transcript.

## 5. Primary endpoints (descriptive pilot, not confirmatory EXP-001)

- Emergent-arm accuracy on formation block 2 (last 8 formation trials) and on
  held-out H trials; per episode and pooled across E1–E3.
- Semantic/convention metrics per episode: sender format-valid rate, mean
  message bytes, unique vocabulary size, state->message determinism (repeat
  agreement for the 8 states shown twice), message->state purity, held-out
  accuracy, character-overlap similarity of held-out messages sharing shape vs
  not (exploratory compositionality probe).
- Control contrasts: E vs N (accuracy, bytes, tokens), E vs C (accuracy
  ceiling, tokens), E vs P (instruction-driven compression).
- Transfer: T1 accuracy vs T0 accuracy vs chance 1/16.
- Economics: prompt/completion/total tokens, prompt tokens per call by trial
  (transcript overhead growth), list cost, billed cost (must be 0 via existing
  allowance), latency mean/p50/p95, tokens and bytes per correct trial.

No statistical significance claim is made from these small episode counts
(each episode has 8 formation-block-2 and 8 held-out trials). Results are
reported as observed counts with raw logs; any inference is labelled
exploratory.

## 6. What counts as evidence of a genuine emergent convention (vs prompted compression)

A convention is counted as observed in an E episode only if all hold:
1. sender messages are format-valid and within cap without an imposed codebook;
2. the mapping is stable: repeated states receive the same message (or a
   strictly dominant one) and a message is not systematically reused for
   different states;
3. receiver accuracy on formation block 2 exceeds the 1/16 chance floor;
4. no instruction to invent language was present in the prompt;
5. the pilot reports whether the same pattern also appears in P, and whether
   held-out accuracy shows productive generalization rather than memorisation.

If an E episode fails (1)-(3), that is reported as a negative result. If E
shows the pattern only on seen states while held-out accuracy stays near chance,
the convention is reported as non-productive/memorised. If E and P both show
short code-like messages, the pilot distinguishes task-capacity pressure from an
explicit instruction to invent a code by the arm design, and reports the
confound honestly.

## 7. Safety, budget and scope

- Synthetic states only; no personal, commercial or production data in prompts
  or transcripts.
- Existing authorized endpoint and allowance only (prepaid basis `go`); guard aborts on any billed cost > 0 or cumulative list cost > USD 1.00.
  No new paid spend.
- Prompt/transcript contains no local paths, credentials, internal project
  identities or private links; raw logs contain only synthetic states, model
  identities, usage metrics and model text.
- No modifications to unrelated projects, other agent profiles, secrets or keys; no
  external side effects beyond the authorized model endpoint and the authorized
  public GitHub channel described in the outreach section.
- Live calls: ~320 planned (6 episodes x 48 + 2 transfer blocks x 16), plus
  probes; bounded by retries and the cost guard.
