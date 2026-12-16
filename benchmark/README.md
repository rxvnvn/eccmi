# eccmi-bench 0.1

Reproducible benchmark for ECCMI experiments. Specification:
`spec/benchmark-v0.1.json`; synthetic task pack: `tasks.json` (16 states, 48
trials, MIT, synthetic). Design rationale: `../design/EXPERIMENT.md`.

## Run (offline, deterministic, no network)

```bash
python3 benchmark/runner.py --offline --seed 101 --out ./eccmi-result.json
```

Offline mode runs deterministic mock agents to verify the harness: EMP/1
envelope through the sandbox, per-agent limits, hash-chained journal, control
arms C0-C5, transfer arm T1, accumulation arm A1, and metric recomputation.
It is a plumbing test. It is **not** evidence about LLM emergence and must not
be cited as such.

## Arms

| Arm | Meaning |
|---|---|
| C0 `no_comm` | chance floor |
| C1 `emergent` | opaque EMP/1 messages, no imposed vocabulary (primary) |
| C2 `imposed` | fixed public codebook baseline |
| C3 `nl` | free-form natural language baseline |
| C4 `random_code` | random mapping unknown to agents |
| C5 `single_agent` | one agent sees and acts |
| T1 `transfer` | C1 then receiver replaced by unseen agent, no dictionary document |
| A1 `accumulation` | four generations sharing a capped knowledge store |

## Output

A JSON report with per-arm `summary` (accuracy, bytes per message, vocab stats,
tokens, cost, latency, injection/secret/limit/decode counters), accuracy by
block, journal event count and journal verification, plus a stable
`report_sha256`. Same seed => same report.

## Live mode

`--live` is disabled in this foundation draft (exit code 2). A live runner is
supplied by an operator using `adapters.py` and any OpenAI-compatible endpoint;
credentials are read from an environment variable name, never printed, and no
paid API is required by the benchmark.
