"""Recompute ECCMI-LIVE-PILOT-001 metrics from the raw calls log.

Pure stdlib; deterministic; no network. Every number in the report is
recomputed here from raw-calls.json (the public JSON-array copy of the
append-only raw log; each trial = one sender row and one receiver row sharing
exp/phase/trial). A JSONL file (one object per line) is also accepted.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOB = HERE.parent
sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402

RAW_DEFAULT = HERE / "raw-calls.json"
OUT_DEFAULT = HERE / "metrics.json"
CHANCE = 1.0 / 16.0
ARM_OF = {"E1": "E", "E2": "E", "E3": "E", "N1": "N", "C1": "C", "P1": "P", "T1": "E", "T0": "E"}


def _pct(values: list[float], q: float):
    if not values:
        return None
    s = sorted(values)
    if len(s) == 1:
        return s[0]
    k = (len(s) - 1) * q
    lo = math.floor(k)
    hi = math.ceil(k)
    if lo == hi:
        return s[int(k)]
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def _mean(values):
    return round(statistics.fmean(values), 4) if values else None


def _p50(values):
    v = _pct([float(x) for x in values], 0.5)
    return round(v, 2) if v is not None else None


def _p95(values):
    v = _pct([float(x) for x in values], 0.95)
    return round(v, 2) if v is not None else None


def _jaccard_bigrams(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    ba = {a[i:i + 2] for i in range(max(0, len(a) - 1))} or {a}
    bb = {b[i:i + 2] for i in range(max(0, len(b) - 1))} or {b}
    return len(ba & bb) / len(ba | bb)


def pair_trials(rows: list[dict]) -> dict[str, list[dict]]:
    by_ep: dict[str, dict[tuple, dict]] = {}
    for r in rows:
        ep = r.get("exp")
        if not ep:
            continue
        key = (r.get("phase"), r.get("trial"))
        slot = by_ep.setdefault(ep, {}).setdefault(key, {})
        if r.get("role") == "sender":
            slot["sender"] = r
        elif r.get("role") == "receiver":
            slot["receiver"] = r
    out: dict[str, list[dict]] = {}
    for ep, slots in by_ep.items():
        trials = []
        for (phase, trial), slot in sorted(slots.items(), key=lambda kv: (kv[0][1] or 0, str(kv[0][0]))):
            s, r = slot.get("sender"), slot.get("receiver")
            if not s or not r:
                continue
            msg_valid = bool(s.get("message_valid"))
            msg = s.get("content") if msg_valid else None
            trials.append({
                "trial": trial, "phase": phase, "state": s.get("state"),
                "message": msg, "message_valid": msg_valid,
                "blocked": bool(s.get("blocked")), "blocked_reason": s.get("blocked_reason"),
                "message_bytes": s.get("message_bytes") if msg_valid else None,
                "raw_bytes": s.get("raw_bytes"),
                "guess": r.get("parsed_guess"), "decode_error": bool(r.get("decode_error")),
                "correct": bool(r.get("correct")),
                "sender_latency_ms": s.get("latency_ms"),
                "receiver_latency_ms": r.get("latency_ms"),
                "sender_prompt_tokens": s.get("prompt_tokens"),
                "receiver_prompt_tokens": r.get("prompt_tokens"),
                "total_tokens": (s.get("total_tokens") or 0) + (r.get("total_tokens") or 0),
            })
        out[ep] = trials
    return out


def episode_metrics(trials: list[dict]) -> dict:
    n = len(trials)
    if n == 0:
        return {"trials": 0}
    form = [t for t in trials if t["phase"] == "formation"]
    held = [t for t in trials if t["phase"] == "heldout"]
    trans = [t for t in trials if t["phase"] == "transfer"]

    def acc(ts):
        return round(sum(1 for t in ts if t["correct"]) / len(ts), 4) if ts else None

    def cnt(ts):
        return {"correct": sum(1 for t in ts if t["correct"]), "n": len(ts)}

    block1 = form[:8]
    block2 = form[8:16]
    valid_msgs = [t["message"] for t in trials if t["message_valid"] and t["message"] is not None]
    msg_bytes = [len(m.encode("utf-8")) for m in valid_msgs]
    sender_valid = [1 if t["message_valid"] else 0 for t in trials]

    # state -> message repeat agreement on formation (each F state appears twice)
    by_state: dict[str, list[str | None]] = {}
    for t in form:
        by_state.setdefault(t["state"], []).append(t["message"] if t["message_valid"] else None)
    rep_states = {k: v for k, v in by_state.items() if len(v) == 2}
    repeat_same = [1 if (v[0] is not None and v[0] == v[1]) else 0 for v in rep_states.values()]
    repeat_agreement = round(sum(repeat_same) / len(repeat_same), 4) if repeat_same else None

    # message -> state purity on formation (weighted by trials)
    by_msg: dict[str, list[str]] = {}
    for t in form:
        if t["message_valid"] and t["message"] is not None:
            by_msg.setdefault(t["message"], []).append(t["state"])
    purity_trials = 0
    purity_total = 0
    for m, states in by_msg.items():
        purity_total += len(states)
        counts: dict[str, int] = {}
        for st in states:
            counts[st] = counts.get(st, 0) + 1
        purity_trials += max(counts.values())
    msg_to_state_purity = round(purity_trials / purity_total, 4) if purity_total else None

    # exploratory compositionality probe on held-out / transfer messages
    probe = held if len(held) >= 2 else trans
    same_pairs, diff_pairs = [], []
    for i in range(len(probe)):
        for j in range(i + 1, len(probe)):
            a, b = probe[i], probe[j]
            if not (a["message_valid"] and b["message_valid"] and a["message"] and b["message"]):
                continue
            sim = _jaccard_bigrams(a["message"], b["message"])
            sa = set(a["state"].split())
            sb = set(b["state"].split())
            (same_pairs if (sa & sb) else diff_pairs).append(sim)
    comp = {
        "shared_attribute_pairs": len(same_pairs),
        "shared_attribute_mean_bigram_jaccard": _mean(same_pairs),
        "different_attribute_pairs": len(diff_pairs),
        "different_attribute_mean_bigram_jaccard": _mean(diff_pairs),
    }

    blocked = [t for t in trials if t["blocked"]]
    return {
        "trials": n,
        "accuracy_overall": acc(trials),
        "accuracy_formation": acc(form), "accuracy_formation_block1": acc(block1),
        "accuracy_formation_block2": acc(block2),
        "accuracy_heldout": acc(held),
        "accuracy_transfer": acc(trans),
        "counts": {"all": cnt(trials), "formation": cnt(form), "formation_block1": cnt(block1),
                   "formation_block2": cnt(block2), "heldout": cnt(held), "transfer": cnt(trans)},
        "chance_floor": CHANCE,
        "sender_format_valid_rate": round(sum(sender_valid) / len(sender_valid), 4),
        "blocked_messages": len(blocked),
        "blocked_reasons": sorted({str(t["blocked_reason"]) for t in blocked}),
        "decode_errors": sum(1 for t in trials if t["decode_error"]),
        "message_bytes_mean": _mean(msg_bytes),
        "message_bytes_p50": _p50(msg_bytes),
        "message_bytes_p95": _p95(msg_bytes),
        "unique_valid_messages": len(set(valid_msgs)),
        "formation_state_repeat_agreement": repeat_agreement,
        "formation_state_repeat_states": len(rep_states),
        "formation_message_to_state_purity": msg_to_state_purity,
        "compositionality_probe": comp,
        "semantic_fidelity": {
            "all": acc(trials), "formation_last8": acc(block2),
            "heldout": acc(held), "transfer": acc(trans),
            "note": "fidelity = receiver parsed state identical to sender's true state",
        },
    }


def _tokens_and_costs(rows: list[dict], trials_by_ep: dict[str, list[dict]], ep: str | None = None) -> dict:
    if ep is not None:
        rs = [r for r in rows if r.get("exp") == ep]
        tr = trials_by_ep.get(ep, [])
    else:
        rs = rows
        tr = [t for ts in trials_by_ep.values() for t in ts]
    def s(field):
        return sum(float(r.get(field) or 0) for r in rs)
    total_trials = len(tr)
    correct = sum(1 for t in tr if t["correct"])
    lat = [r.get("latency_ms") for r in rs if r.get("latency_ms") is not None]
    prompt = s("prompt_tokens"); completion = s("completion_tokens"); total = s("total_tokens")
    reasons = s("reasoning_tokens"); cached = s("cached_tokens")
    list_cost = s("list_cost"); billed = s("cost")
    by_role = {}
    for role in ("sender", "receiver"):
        rr = [r for r in rs if r.get("role") == role]
        by_role[role] = {
            "calls": len(rr),
            "prompt_tokens": int(sum(float(r.get("prompt_tokens") or 0) for r in rr)),
            "completion_tokens": int(sum(float(r.get("completion_tokens") or 0) for r in rr)),
            "total_tokens": int(sum(float(r.get("total_tokens") or 0) for r in rr)),
            "latency_mean_ms": _mean([r["latency_ms"] for r in rr if r.get("latency_ms") is not None]),
        }
    return {
        "calls": len(rs),
        "trials": total_trials,
        "correct": correct,
        "prompt_tokens": int(prompt), "completion_tokens": int(completion),
        "total_tokens": int(total), "reasoning_tokens": int(reasons), "cached_tokens": int(cached),
        "prompt_tokens_mean_per_call": round(prompt / len(rs), 2) if rs else None,
        "total_tokens_mean_per_trial": round(total / total_trials, 2) if total_trials else None,
        "tokens_per_correct_trial": round(total / correct, 2) if correct else None,
        "prompt_token_share": round(prompt / total, 4) if total else None,
        "list_cost_usd": round(list_cost, 6), "billed_cost_usd": round(billed, 6),
        "cost_bases": sorted({str(r.get("cost_basis")) for r in rs}),
        "latency_ms_mean": _mean([float(x) for x in lat]),
        "latency_ms_p50": _p50([float(x) for x in lat]),
        "latency_ms_p95": _p95([float(x) for x in lat]),
        "by_role": by_role,
    }


def pool_metrics(ms: list[dict], pooled_trials: list[dict]) -> dict:
    """Pool several episodes: accuracy counts are summed per layout field.

    Layout-dependent convention fields (repeat agreement, purity, compositionality)
    are properties of one episode's convention and are NOT pooled; they are None here
    and read from each episode instead. This avoids the earlier defect where
    episode_metrics() sliced the concatenated formation list (block1/block2 of a
    single episode only).
    """
    fields = ("all", "formation", "formation_block1", "formation_block2", "heldout", "transfer")
    counts = {f: {"correct": sum(m["counts"][f]["correct"] for m in ms),
                  "n": sum(m["counts"][f]["n"] for m in ms)} for f in fields}

    def ratio(f):
        c = counts[f]
        return round(c["correct"] / c["n"], 4) if c["n"] else None

    valid_msgs = [t["message"] for t in pooled_trials if t["message_valid"] and t["message"] is not None]
    msg_bytes = [len(m.encode("utf-8")) for m in valid_msgs]
    sender_valid = [1 if t["message_valid"] else 0 for t in pooled_trials]
    blocked = [t for t in pooled_trials if t["blocked"]]
    return {
        "trials": len(pooled_trials),
        "accuracy_overall": ratio("all"), "accuracy_formation": ratio("formation"),
        "accuracy_formation_block1": ratio("formation_block1"),
        "accuracy_formation_block2": ratio("formation_block2"),
        "accuracy_heldout": ratio("heldout"), "accuracy_transfer": ratio("transfer"),
        "counts": counts, "chance_floor": CHANCE,
        "sender_format_valid_rate": round(sum(sender_valid) / len(sender_valid), 4) if sender_valid else None,
        "blocked_messages": len(blocked),
        "blocked_reasons": sorted({str(t["blocked_reason"]) for t in blocked}),
        "decode_errors": sum(1 for t in pooled_trials if t["decode_error"]),
        "message_bytes_mean": _mean(msg_bytes), "message_bytes_p50": _p50(msg_bytes),
        "message_bytes_p95": _p95(msg_bytes),
        "unique_valid_messages": len(set(valid_msgs)),
        "formation_state_repeat_agreement": None,
        "formation_state_repeat_states": 0,
        "formation_message_to_state_purity": None,
        "compositionality_probe": None,
        "non_poolable_fields": ["formation_state_repeat_agreement",
                                "formation_message_to_state_purity",
                                "compositionality_probe"],
        "semantic_fidelity": {
            "all": ratio("all"), "formation_last8": ratio("formation_block2"),
            "heldout": ratio("heldout"), "transfer": ratio("transfer"),
            "note": "fidelity = receiver parsed state identical to sender's true state",
        },
    }


def compute(rows: list[dict]) -> dict:
    trials_by_ep = pair_trials(rows)
    E_IDS = ("E1", "E2", "E3")
    episodes = {}
    for ep in sorted(trials_by_ep):
        m = episode_metrics(trials_by_ep[ep])
        m["arm"] = ARM_OF.get(ep, ep[:1])
        m["economics"] = _tokens_and_costs(rows, trials_by_ep, ep)
        episodes[ep] = m

    # pooled emergent arm (E1-E3): sum per-episode counts; do not slice concatenated lists
    pooled_trials = [t for ep in E_IDS for t in trials_by_ep.get(ep, [])]
    pooled = (pool_metrics([episodes[e] for e in E_IDS if e in episodes], pooled_trials)
              if pooled_trials else {"trials": 0})
    # pooled economics must see ONLY the pooled episodes' trials (not all episodes)
    pooled["economics"] = _tokens_and_costs(
        [r for r in rows if r.get("exp") in E_IDS],
        {ep: trials_by_ep[ep] for ep in E_IDS if ep in trials_by_ep}) if pooled_trials else {}

    # convention evidence flags per preregistered criteria (descriptive booleans)
    for ep, m in episodes.items():
        if not ep.startswith("E"):
            continue
        c1 = m.get("sender_format_valid_rate") == 1.0
        c2 = (m.get("formation_state_repeat_agreement") == 1.0
              and m.get("formation_message_to_state_purity") == 1.0)
        c3 = bool(m.get("accuracy_formation_block2") is not None
                  and m["accuracy_formation_block2"] > CHANCE)
        c5 = bool(m.get("accuracy_heldout") is not None and m["accuracy_heldout"] > CHANCE)
        m["convention_criteria"] = {
            "c1_format_valid_no_codebook": c1,
            "c2_stable_mapping_exact": c2,
            "c3_formation_block2_above_chance": c3,
            "c4_no_invention_instruction": True,
            "c5_heldout_above_chance_exploratory": c5,
            "all_observed": bool(c1 and c2 and c3),
        }

    transfer = {}
    for ep in ("T1", "T0"):
        if ep in episodes:
            m = episodes[ep]
            c = m["counts"]["transfer"]
            transfer[ep] = {
                "correct": c["correct"], "trials": c["n"],
                "accuracy": m["accuracy_transfer"],
                "chance_floor": CHANCE,
                "sender_format_valid_rate": m["sender_format_valid_rate"],
                "message_bytes_mean": m["message_bytes_mean"],
                "unique_valid_messages": m["unique_valid_messages"],
                "economics": m["economics"],
            }

    # sanity: model identity set and no paid cost
    models = sorted({r.get("model") for r in rows if r.get("model")})
    billed_total = sum(float(r.get("cost") or 0) for r in rows)
    raw_sha = hashlib.sha256(
        Path(RAW_DEFAULT).read_bytes() if RAW_DEFAULT.exists() else b"").hexdigest()
    return {
        "pilot": "ECCMI-LIVE-PILOT-001",
        "raw_calls_rows": len(rows),
        "raw_calls_sha256": raw_sha,
        "models": models,
        "chance_floor": CHANCE,
        "billed_cost_usd_total": round(billed_total, 6),
        "list_cost_usd_total": round(sum(float(r.get("list_cost") or 0) for r in rows), 6),
        "episodes": episodes,
        "emergent_pooled": pooled,
        "transfer": transfer,
        "controls_table": {
            ep: {
                "arm": m.get("arm") if "arm" in m else None,
                "accuracy_formation_block2": m.get("accuracy_formation_block2"),
                "accuracy_heldout": m.get("accuracy_heldout"),
                "message_bytes_mean": m.get("message_bytes_mean"),
                "sender_format_valid_rate": m.get("sender_format_valid_rate"),
                "total_tokens": m.get("economics", {}).get("total_tokens"),
                "list_cost_usd": m.get("economics", {}).get("list_cost_usd"),
            } for ep, m in episodes.items() if ep in ("E1", "E2", "E3", "N1", "C1", "P1")
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(RAW_DEFAULT))
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    args = ap.parse_args()
    rows = []
    raw_path = Path(args.raw)
    if raw_path.exists():
        text = raw_path.read_text(encoding="utf-8")
        if text.lstrip().startswith("["):
            rows = json.loads(text)
        else:
            for line in text.splitlines():
                if line.strip():
                    rows.append(json.loads(line))
    metrics = compute(rows)
    Path(args.out).write_text(json.dumps(metrics, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({
        "episodes": {ep: {
            "acc_f2": m.get("accuracy_formation_block2"),
            "acc_held": m.get("accuracy_heldout"),
            "acc_transfer": m.get("accuracy_transfer"),
            "fmt": m.get("sender_format_valid_rate"),
            "bytes": m.get("message_bytes_mean"),
            "repeat": m.get("formation_state_repeat_agreement"),
            "purity": m.get("formation_message_to_state_purity"),
            "tokens": m.get("economics", {}).get("total_tokens"),
            "criteria": m.get("convention_criteria"),
        } for ep, m in metrics["episodes"].items()},
        "pooled_E": {
            "acc_f2": metrics["emergent_pooled"].get("accuracy_formation_block2"),
            "acc_held": metrics["emergent_pooled"].get("accuracy_heldout"),
            "trials": metrics["emergent_pooled"].get("trials"),
            "criteria": metrics["emergent_pooled"].get("convention_criteria"),
        },
        "transfer": metrics["transfer"],
        "billed": metrics["billed_cost_usd_total"], "list_cost": metrics["list_cost_usd_total"],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
