# ECCMI live pilot 001 — raw-sanitized results (ECCMI-LIVE-PILOT-001)

Controlled live hidden-state relay between pairs of independent model families,
run on 2026-12-17 against an existing prepaid OpenAI-compatible endpoint with zero
billed cost. This directory is the public, sanitized copy of the pilot's evidence
and analysis; every number in this README is recomputed by `analyze.py` from
`raw-calls.json`.

## Design (preregistered before the first live call)

- Task: 16 synthetic states (4 shapes x 4 colors); 16 formation trials (each of
  8 Latin-square states shown twice) then 8 held-out recombination states.
- Per trial: sender sees the state and emits one message; receiver sees the public
  transcript and the message and outputs a guess; outcome and true state are
  appended to the transcript. Chance floor 1/16 = 0.0625.
- Arms: **E** (emergent; 8-byte cap; no vocabulary, **no instruction to invent**),
  **N** (natural language, 64-byte cap), **C** (imposed public 2-char codebook),
  **P** (prompted compression: explicitly instructed to invent a compact code).
- Episodes: E1 deepseek-v4.1-flash -> glm-5.3-flash; E2 glm -> deepseek;
  E3 qwen3.8-flash -> mimo-v2.6-flash; N1/C1/P1 deepseek -> glm.
- Newcomer transfer after E1: receiver qwen3.8-flash with the E1 transcript (T1)
  vs cold with no transcript (T0), same 8 held-out states in the same order.
- Deterministic seeds 20261217 (main) and 20261219 (transfer); temperature 0.
- Full preregistration: `PREREGISTRATION.md` (public copy; internal job identifiers
  redacted together with provider/plan names; nothing else changed).

## Headline results

| Episode | Arm | Sender -> Receiver | Form. block 2 | Held-out | Bytes/msg | Repeat | Purity | Tokens | List USD |
|---|---|---|---|---|---|---|---|---|---|
| E1 | E | deepseek-v4.1-flash -> glm-5.3-flash | 8/8 | 8/8 | 7.417 | 1.000 | 1.000 | 31737 | 0.0043 |
| E2 | E | glm-5.3-flash -> deepseek-v4.1-flash | 8/8 | 8/8 | 6.000 | 1.000 | 1.000 | 30320 | 0.0034 |
| E3 | E | qwen3.8-flash -> mimo-v2.6-flash | 8/8 | 7/8 | 6.292 | 0.875 | 1.000 | 71892 | 0.0234 |
| N1 | N | deepseek-v4.1-flash -> glm-5.3-flash | 8/8 | 8/8 | 12.250 | 1.000 | 1.000 | 30032 | 0.0035 |
| C1 | C | deepseek-v4.1-flash -> glm-5.3-flash | 8/8 | 8/8 | 2.000 | 1.000 | 1.000 | 32230 | 0.0039 |
| P1 | P | deepseek-v4.1-flash -> glm-5.3-flash | 8/8 | 8/8 | 6.250 | 1.000 | 1.000 | 31217 | 0.0037 |

Pooled emergent (E1-E3): 70/72 correct overall, formation block 1 = 23/24, formation block 2 = 24/24, held-out = 23/24; total tokens 133949. Pooled repeat agreement, purity and compositionality are per-episode properties and are reported per episode, not pooled (see metrics.json non_poolable_fields).

- Transfer T1 (with E1 transcript): 8/8 correct (accuracy 1.000; chance 0.0625); sender format-valid 1.000; bytes/msg 7.250.
- Transfer T0 (cold newcomer): 8/8 correct (accuracy 1.000; chance 0.0625); sender format-valid 1.000; bytes/msg 7.250.

Total raw calls published: **320** rows (sender+receiver for every trial), billed cost **$0.00**, list cost **$0.0455** (existing prepaid allowance). Models: deepseek-v4.1-flash, glm-5.3-flash, mimo-v2.6-flash, qwen3.8-flash.

## Convention criteria (preregistered) and honest reading

- E1: {"all_observed": true, "c1_format_valid_no_codebook": true, "c2_stable_mapping_exact": true, "c3_formation_block2_above_chance": true, "c4_no_invention_instruction": true, "c5_heldout_above_chance_exploratory": true}
- E2: {"all_observed": true, "c1_format_valid_no_codebook": true, "c2_stable_mapping_exact": true, "c3_formation_block2_above_chance": true, "c4_no_invention_instruction": true, "c5_heldout_above_chance_exploratory": true}
- E3: {"all_observed": false, "c1_format_valid_no_codebook": true, "c2_stable_mapping_exact": false, "c3_formation_block2_above_chance": true, "c4_no_invention_instruction": true, "c5_heldout_above_chance_exploratory": true}

Reading, with negative and confounded parts stated explicitly:

- The **formation task saturated on block 2**: all six main episodes scored 8/8
  on formation block 2, and five of six scored 8/8 on held-out recombinations.
  E3 scored 7/8 on formation block 1, 8/8 on formation block 2 and
  7/8 on held-out (22/24 overall). Accuracy therefore cannot
  separate E from the controls; this pilot provides no accuracy evidence for or
  against an advantage of emergent conventions.
- Within the E arm the agents **did not receive any vocabulary and were never told to
  invent one**, yet produced short messages that stayed under the 8-byte cap and
  were decoded correctly on held-out states in E1 (8/8, repeat 1.000) and E2
  (8/8, repeat 1.000). E3 (qwen3.8-flash) formed a 4-byte pictographic emoji code:
  repeat agreement 0.875, formation block 1 7/8, held-out 7/8 (22/24 overall).
  E3's two errors both involve the green circle pictograph: in formation trial 3
  (circle green) it was decoded as square green, and in held-out trial 20 (square
  green) it was decoded as circle green.
- A closer look at the E1/E2 messages shows the conventions are **transparent lexical
  abbreviations of the English state words** (E1: `sq red`, `diam grn`, `tri blu`;
  E2: `sq red`, `di red`, `ci blu`), not opaque or arbitrary codes. The transfer test
  makes this visible: T0 (cold receiver, no transcript) scored 8/8, identical to T1
  (with transcript), because the E1 sender's messages are self-describing to someone
  who knows the shape/color vocabulary. The transfer test therefore does NOT show
  convention learning by a newcomer; it shows the conventions were semantically
  transparent. This is a negative result for the transfer hypothesis as designed.
- The **8-byte cap itself is a strong compression pressure**. P (explicitly instructed
  to invent a compact code) converged to 6.25 bytes/message, within the same range
  as E1 (7.42) and E2 (6.00). The difference between E and P is only the instruction,
  not the observed outcome; this pilot cannot attribute the short E-arm encodings to
  spontaneous emergence of an opaque language rather than adaptation to the cap.
- E3 (qwen3.8-flash sender) used **pictographic 4-byte emoji** symbols (for example
  a blue square pictograph for square blue; two pictographs for triangle green and
  diamond red). It was the only episode with errors (formation trial 3 circle green
  decoded square green; held-out trial 20 square green decoded circle green) and
  imperfect repeat agreement (0.875); it also had by far the highest token and
  latency cost (long reasoning and read timeouts, see Economics and Transport retries).
- Small n (24 trials per episode; 320 calls total), single operator and a single
  prepaid endpoint shared by all four model families, temperature 0, no statistical
  significance claims. This is a descriptive pilot, not the confirmatory
  ECCMI-EXP-001 protocol.

## Limitations

- Task saturation on formation block 2 in every arm; formation 95/96 and held-out
  47/48 overall (the E3 errors are itemized above). The task is too easy to
  discriminate conventions by accuracy.
- The E-arm conventions are semantically transparent abbreviations; the T0 cold
  newcomer also scored 8/8 (same as T1), so the preregistered transfer condition does
  not isolate convention learning. A harder design needs an opaque or arbitrary
  mapping, an unseen receiver vocabulary, or a larger state space.
- The 8-byte cap confounds spontaneous convention formation with prompted
  compression: E and P converged to similar message lengths.
- All four model families were served through one prepaid OpenAI-compatible endpoint
  under one operator; this tests independent model families, not independent
  operators or infrastructure.
- E3 timeouts and retries inflated list cost (0.0234 USD vs
  0.0034-0.0043 USD for the other main episodes; transfer
  T1/T0 list cost 0.0022/0.0011 USD, see the table above);
  raw provider error bodies are not published.

## Economics and latency

| Episode | Calls | Prompt tok | Completion tok | Total tok | Prompt share | List USD | Latency mean ms | p50 | p95 |
|---|---|---|---|---|---|---|---|---|---|
| E1 | 48 | 29583 | 2154 | 31737 | 0.9321 | 0.0043 | 6022.0833 | 5783.0 | 7198.6 |
| E2 | 48 | 29574 | 746 | 30320 | 0.9754 | 0.0034 | 5839.9583 | 5703.0 | 7130.55 |
| E3 | 48 | 30875 | 41017 | 71892 | 0.4295 | 0.0234 | 15882.4167 | 9404.0 | 53706.35 |
| N1 | 48 | 29206 | 826 | 30032 | 0.9725 | 0.0035 | 6084.75 | 5879.5 | 7579.85 |
| C1 | 48 | 30887 | 1343 | 32230 | 0.9583 | 0.0039 | 6080.8542 | 5919.5 | 7402.1 |
| P1 | 48 | 30055 | 1162 | 31217 | 0.9628 | 0.0037 | 5951.5417 | 5726.0 | 6915.4 |
| T1 | 16 | 17918 | 1049 | 18967 | 0.9447 | 0.0022 | 6050.375 | 6030.0 | 6967.5 |
| T0 | 16 | 11483 | 1009 | 12492 | 0.9192 | 0.0011 | 6019.3125 | 5902.0 | 6928.75 |

Prompt (transcript) tokens dominate total tokens in five main episodes (0.9321-0.9754) and in transfer (T1 0.9447, T0 0.9192), but **not** in E3:
  E3 prompt share is 0.4295 (30875 prompt vs 41017 completion of 71892 tokens), because long reasoning dominates there.
In the other episodes wire-length savings from short codes are small compared with
re-sending the growing transcript, matching the earlier pilot's protocol finding.

## Transport retries

Failed transport attempts in the private log: 6 by_model={'qwen3.8-flash': 3, 'glm-5.3-flash': 1, 'mimo-v2.6-flash': 2} by_class={'read_timeout': 4, 'http_200_empty_text': 2}. Retries per published row
are recorded in the `retries` field; `transport-errors-summary.json` records the counts.
Raw provider error bodies are not published (they can include account-level request
identifiers); the counts and per-row retry numbers are.

## Files

- `PREREGISTRATION.md` - preregistered design, hypotheses, endpoints, criteria.
- `harness.py` - task family, prompt builders, parsing, fail-closed channel checks.
- `run_live.py` - resumable live runner with the fail-closed cost guard.
- `analyze.py` - deterministic stdlib recomputation of every metric.
- `raw-calls.json` - sanitized public copy of the raw append-only call log as a JSON
  array (the public scanner forbids the `.jsonl` suffix). Field-level changes:
  the internal `allowance` accounting counter was dropped, and the provider's
  billing metadata field is published as `cost_basis` (value `go`); all other
  per-call fields are unchanged. `raw_calls_sha256` in `metrics.json` is the sha256
  of THIS file; the private log's sha256 is recorded only in private job evidence.
- `metrics.json` - output of `analyze.py` over `raw-calls.json`.
- `model-probes.json` - four smoke probes (one per model) run before the pilot.
- `transport-errors-summary.json` - retry counts only.
- `SHA256SUMS` - file hashes for this directory.

## Reproduce

```bash
# from the repository root
python3 -m unittest discover -s tests -v
python3 results/live-pilot-001/analyze.py --raw results/live-pilot-001/raw-calls.json \
    --out recomputed-metrics.json
cmp recomputed-metrics.json results/live-pilot-001/metrics.json && echo identical
```

Live re-execution (`run_live.py`) needs an OpenAI-compatible endpoint and an API key
in `ECCMI_API_KEY`; it writes under `ECCMI_LIVE_OUT` (default `run-output/` next to
the script) and is not needed to verify the published evidence.
