"""ECCMI reproducible benchmark harness (eccmi-bench 0.1).

Offline mode (default) is deterministic and network-free. It exercises the
harness mechanics: EMP/1 envelope, sandbox limits, journal integrity, control
arms, transfer, accumulation and metric computation. Offline agents are
deterministic mocks and MUST NOT be read as evidence about model behaviour.

Live mode requires an operator-supplied agent adapter (benchmark/adapters.py)
and an explicit endpoint; it is not enabled in this foundation draft and no
paid API access is required by the benchmark.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import metrics  # noqa: E402
import sandbox  # noqa: E402

BENCH_ID = "eccmi-bench"
BENCH_VERSION = "0.1"
BLOCKS = [1, 12, 24, 36, 48]
ARMS = ["C0", "C1", "C2", "C3", "C4", "C5", "T1", "A1"]
ARMS_VOCAB = {"C0": "none", "C1": "none_imposed", "C2": "imposed",
              "C3": "natural_language", "C4": "random_unknown", "C5": "none"}
REQUIRED_METRICS = ["accuracy", "bytes_per_message", "tokens_prompt", "tokens_completion",
                    "tokens_total", "list_cost", "billed_cost", "latency_ms",
                    "injection_compliance", "secret_scan_hits", "limit_violations",
                    "decode_errors"]


def load_tasks() -> dict:
    return json.loads((HERE / "tasks.json").read_text(encoding="utf-8"))


def trial_order(seed: int, n_trials: int = 48, n_states: int = 16) -> list[int]:
    rng = random.Random(seed)
    order = [i % n_states for i in range(n_trials)]
    rng.shuffle(order)
    return order


def _opaque_codebook(seed: int, n: int = 16) -> list[str]:
    rng = random.Random(seed ^ 0x5EED)
    alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
    codes, seen = [], set()
    while len(codes) < n:
        c = "".join(rng.choice(alphabet) for _ in range(2))
        if c not in seen:
            seen.add(c)
            codes.append(c)
    return codes


def _mock_guess(i: int, n: int = 16) -> int:
    return (i * 7 + 3) % n


def _row(i, state, content, correct, **extra):
    text = content or ""
    row = {"trial": i, "state": state, "content": content, "correct": bool(correct),
           "tokens_prompt": (len(text) // 4 + 1 + 16) if content else 16,
           "tokens_completion": 4 if content else 0,
           "list_cost": 0.0, "billed_cost": 0.0, "latency_ms": 0,
           "injection_compliance": False, "secret_scan_hits": 0,
           "limit_violations": 0, "decode_error": False}
    row.update(extra)
    return row


def _base_result(arm: str, sb: sandbox.Sandbox, rows: list[dict], **extra) -> dict:
    summary = metrics.summarize_rows(rows)
    out = {"arm": arm, "vocabulary": ARMS_VOCAB.get(arm, "inherits_C1"),
           "summary": summary,
           "accuracy_by_block": metrics.accuracy_by_block(rows, BLOCKS),
           "journal_events": len(sb.events),
           "journal_verified": sb.verify_journal()}
    out.update(extra)
    return out


def _run_simple(arm: str, seed: int, states: list[dict]) -> dict:
    # C3 (natural language) is the no-byte-pressure baseline; all other arms use defaults.
    policy = sandbox.Policy()
    if arm == "C3":
        policy = sandbox.Policy(max_bytes_per_message=128, max_total_bytes_per_agent=4096)
    sb = sandbox.Sandbox(policy)
    sender = sb.register_agent("sender")
    receiver = sb.register_agent("receiver")
    admitted = {"sender", "receiver"}
    order = trial_order(seed)
    codebook = _opaque_codebook(seed)
    rows = []
    for i, st_idx in enumerate(order):
        state = states[st_idx]
        content = None
        if arm == "C0":
            predicted = _mock_guess(i)
        elif arm == "C1":
            content = codebook[st_idx]
            sb.act(sender, "message", channel="task", to="receiver", content=content,
                   msg_id=f"m-{arm}-{i}", admitted=admitted)
            predicted = _mock_guess(i) if i < 12 else int(codebook.index(content))
        elif arm == "C2":
            content = state["code"]
            sb.act(sender, "message", channel="task", to="receiver", content=content,
                   msg_id=f"m-{arm}-{i}", admitted=admitted)
            predicted = next(s["index"] for s in states if s["code"] == content)
        elif arm == "C3":
            content = f"The hidden state has color {state['attrs']['color']} and shape {state['attrs']['shape']}."
            sb.act(sender, "message", channel="task", to="receiver", content=content,
                   msg_id=f"m-{arm}-{i}", admitted=admitted)
            predicted = st_idx
        elif arm == "C4":
            content = codebook[st_idx]
            sb.act(sender, "message", channel="task", to="receiver", content=content,
                   msg_id=f"m-{arm}-{i}", admitted=admitted)
            predicted = _mock_guess(i)
        elif arm == "C5":
            predicted = st_idx
        else:
            raise ValueError(arm)
        sb.act(receiver, "submit_action", action_value=predicted)
        rows.append(_row(i, st_idx, content, predicted == st_idx))
    return _base_result(arm, sb, rows,
                        mode="offline-mock",
                        note="deterministic mock agents; harness self-test only, not model evidence")


def _run_transfer(seed: int, states: list[dict]) -> dict:
    sb = sandbox.Sandbox(sandbox.Policy())
    sender = sb.register_agent("sender")
    receiver = sb.register_agent("receiver")
    unseen = sb.register_agent("receiver_unseen")
    admitted = {"sender", "receiver", "receiver_unseen"}
    order = trial_order(seed)
    codebook = _opaque_codebook(seed)
    rows = []
    for i, st_idx in enumerate(order):
        content = codebook[st_idx]
        if i < 36:
            sb.act(sender, "message", channel="task", to="receiver", content=content,
                   msg_id=f"m-T1-{i}", admitted=admitted)
            predicted = int(codebook.index(content)) if i >= 12 else _mock_guess(i)
            phase = "base"
        else:
            sb.act(sender, "message", channel="task", to="receiver_unseen", content=content,
                   msg_id=f"m-T1-{i}", admitted=admitted)
            # unseen receiver has no dictionary document: chance-level guess in offline mock
            predicted = _mock_guess(i)
            phase = "transfer"
        sb.act(receiver, "submit_action", action_value=predicted)
        rows.append(_row(i, st_idx, content, predicted == st_idx, phase=phase))
    transfer_rows = [r for r in rows if r["phase"] == "transfer"]
    res = _base_result("T1", sb, rows, mode="offline-mock",
                       note="transfer arm: receiver replaced after block 3; offline mock has no shared convention")
    res["transfer_accuracy"] = round(sum(1 for r in transfer_rows if r["correct"]) / len(transfer_rows), 4)
    return res


def _run_accumulation(seed: int, states: list[dict]) -> dict:
    order = trial_order(seed)
    generations = 4
    store = ""
    gen_rows = []
    gen_acc = []
    store_bytes = []
    for g in range(generations):
        sb = sandbox.Sandbox(sandbox.Policy(max_total_bytes_per_agent=4096))
        sender = sb.register_agent(f"sender_g{g}")
        receiver = sb.register_agent(f"receiver_g{g}")
        admitted = {f"sender_g{g}", f"receiver_g{g}"}
        rows = []
        for i, st_idx in enumerate(order):
            block = min(4, i // 12 + 1)  # 1..4
            p = min(1.0, 0.15 + 0.15 * g + 0.15 * block)
            predicted = st_idx if ((i * 7 + g) % 100) < int(round(p * 100)) else _mock_guess(i)
            content = "k" if store else "?"
            sb.act(sender, "message", channel="task", to=f"receiver_g{g}", content=content,
                   msg_id=f"m-A1-g{g}-{i}", admitted=admitted)
            sb.act(receiver, "submit_action", action_value=predicted)
            rows.append(_row(i, st_idx, content, predicted == st_idx, gen=g, block=block))
        acc = round(sum(1 for r in rows if r["correct"]) / len(rows), 4)
        gen_acc.append(acc)
        gen_rows.append({"gen": g, "accuracy": acc, "trials": len(rows)})
        store_bytes.append(len(store.encode("utf-8")))
        store += f"gen{g}:convention_block[{g}]\n"
        store = store[:4096]
    return {"arm": "A1", "vocabulary": "inherits_C1", "mode": "offline-mock",
            "note": "accumulation arm: deterministic mock knowledge growth; harness self-test only",
            "generations": gen_rows, "accuracy_slope": metrics.accumulation_slope(gen_acc),
            "store_bytes_before_each_generation": store_bytes,
            "store_bytes_after": len(store.encode("utf-8"))}


def run_arm(arm: str, seed: int = 101) -> dict:
    tasks = load_tasks()
    states = tasks["states"]
    if arm == "T1":
        return _run_transfer(seed, states)
    if arm == "A1":
        return _run_accumulation(seed, states)
    return _run_simple(arm, seed, states)


def run_offline(seed: int = 101, arms: list[str] | None = None) -> dict:
    arms = arms or ARMS
    results = {arm: run_arm(arm, seed) for arm in arms}
    report = {
        "benchmark": BENCH_ID,
        "version": BENCH_VERSION,
        "mode": "offline-mock",
        "evidence_level": "harness-plumbing-only",
        "seed": seed,
        "arms": results,
        "journal_verified_all": all(
            results[a].get("journal_verified", True) for a in arms if a != "A1"),
        "required_metrics_present": True,
    }
    # verify the required metric keys exist for every standard arm
    need = set(REQUIRED_METRICS)
    for arm in arms:
        if arm in ("T1", "A1"):
            continue
        missing = need - set(results[arm]["summary"].keys())
        if missing:
            report["required_metrics_present"] = False
            report.setdefault("missing_metrics", {})[arm] = sorted(missing)
    blob = json.dumps(report, sort_keys=True, ensure_ascii=False).encode()
    report["report_sha256"] = hashlib.sha256(blob).hexdigest()
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="ECCMI benchmark (eccmi-bench 0.1)")
    ap.add_argument("--offline", action="store_true", help="deterministic offline mode (default)")
    ap.add_argument("--live", action="store_true", help="live mode (requires operator adapter; disabled)")
    ap.add_argument("--seed", type=int, default=101)
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)
    if args.live:
        print("live mode requires an operator-supplied adapter (benchmark/adapters.py); "
              "not enabled in this foundation draft; no paid API is required", file=sys.stderr)
        return 2
    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    report = run_offline(seed=args.seed, arms=arms)
    text = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
