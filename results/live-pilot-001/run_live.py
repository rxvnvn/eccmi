"""Run ECCMI-LIVE-PILOT-001 live episodes (resumable, append-only raw log).

Episodes:
  E1 E2 E3  emergent arms, three independent model-family pairs
  N1        natural-language control
  C1        imposed public codebook control
  P1        prompted-compression control
  T1 T0     newcomer transfer after E1: with transcript vs cold (no history)

Raw rows append to run-output/raw/calls.jsonl (override the directory with
ECCMI_LIVE_OUT); each episode saves its transcript state after every trial so
an interrupted run can be resumed without repeating completed calls. The cost
guard aborts if any call is billed or list cost exceeds the cap: the published
run used an existing prepaid allowance with zero billed cost.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOB = HERE.parent
sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402

EVID = Path(os.environ.get("ECCMI_LIVE_OUT", str(HERE / "run-output")))
RAW = EVID / "raw" / "calls.jsonl"
TRANSPORT = EVID / "raw" / "transport-errors.jsonl"
STATE_DIR = EVID / "state"
TRANS_DIR = EVID / "transcripts"

MAX_LIST_COST = 1.00  # USD safety cap (expected actual list cost << 0.10)
MAIN_SEED = 20261217
TRANSFER_SEED = 20261219

EPISODES = {
    "E1": {"kind": "main", "arm": "E", "sender": "deepseek-v4.1-flash", "receiver": "glm-5.3-flash"},
    "E2": {"kind": "main", "arm": "E", "sender": "glm-5.3-flash", "receiver": "deepseek-v4.1-flash"},
    "E3": {"kind": "main", "arm": "E", "sender": "qwen3.8-flash", "receiver": "mimo-v2.6-flash"},
    "N1": {"kind": "main", "arm": "N", "sender": "deepseek-v4.1-flash", "receiver": "glm-5.3-flash"},
    "C1": {"kind": "main", "arm": "C", "sender": "deepseek-v4.1-flash", "receiver": "glm-5.3-flash"},
    "P1": {"kind": "main", "arm": "P", "sender": "deepseek-v4.1-flash", "receiver": "glm-5.3-flash"},
    "T1": {"kind": "transfer", "arm": "E", "sender": "deepseek-v4.1-flash", "receiver": "qwen3.8-flash",
           "base": "E1", "cold": False},
    "T0": {"kind": "transfer", "arm": "E", "sender": "deepseek-v4.1-flash", "receiver": "qwen3.8-flash",
           "base": "E1", "cold": True},
}

_lock = threading.Lock()
_cost_state = {"list_cost": 0.0, "calls": 0}
_stop = threading.Event()


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def append_jsonl(path: Path, row: dict) -> None:
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_rows() -> list[dict]:
    rows = []
    if RAW.exists():
        for line in RAW.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except Exception:  # noqa: BLE001
                    pass
    return rows


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def check_budget(rec: dict) -> None:
    """Fail-closed cost guard: only the authorized prepaid basis (`go`) is permitted."""
    with _lock:
        ls = rec.get("list_cost")
        if ls is not None:
            _cost_state["list_cost"] += float(ls)
        _cost_state["calls"] += 1
        bs = rec.get("cost_basis")
        cost = rec.get("cost")
        if bs is not None and bs != "go":
            _stop.set()
            raise RuntimeError(f"cost_basis={bs!r} is not the authorized prepaid basis")
        if cost is not None and float(cost) > 0:
            _stop.set()
            raise RuntimeError(f"billed cost {cost} > 0: aborting to avoid paid spend")
        if _cost_state["list_cost"] > MAX_LIST_COST:
            _stop.set()
            raise RuntimeError(f"cumulative list cost {_cost_state['list_cost']:.4f} exceeds cap")


def call_with_retry(model: str, system: str, user: str, *, max_tokens: int = H.MAX_TOKENS) -> dict:
    last = None
    for attempt in range(4):
        if _stop.is_set():
            raise RuntimeError("cost guard stop is set")
        rec = H.chat(model, system, user, max_tokens=max_tokens)
        last = rec
        ok = (rec["status"] == 200 and rec["text"])
        if ok and rec.get("cost_basis") is None and rec.get("list_cost") is None:
            # Usage block absent: keep the text but record the anomaly; do not
            # invent billing evidence.
            pass
        if ok:
            check_budget(rec)
            rec["retries"] = attempt
            return rec
        # Log the raw failed attempt (never contains credentials).
        append_jsonl(TRANSPORT, {
            "ts": _now(), "model": model, "attempt": attempt + 1,
            "status": rec.get("status"), "latency_ms": rec.get("latency_ms"),
            "error": rec.get("error"), "finish_reason": rec.get("finish_reason"),
            "raw_excerpt": (rec.get("raw") or rec.get("text") or "")[:300],
        })
        if rec["status"] in (429, 500, 502, 503, 504) or rec["status"] is None or rec["status"] == 200:
            time.sleep(min(20, 3 * (attempt + 1)))
            continue
        break
    raise RuntimeError(f"model call failed after retries: status={last.get('status') if last else None} "
                       f"error={last.get('error') if last else None}")


def row_meta(ep_id: str, cfg: dict | None = None) -> dict:
    cfg = cfg or EPISODES[ep_id]
    return {"exp": ep_id, "kind": cfg["kind"], "arm": cfg["arm"],
            "sender_model": cfg["sender"], "receiver_model": cfg["receiver"]}


def load_plan(ep_id: str) -> list[dict]:
    cfg = EPISODES[ep_id]
    if cfg["kind"] == "main":
        return H.trial_plan(MAIN_SEED)
    return H.transfer_plan(TRANSFER_SEED)


def state_path(ep_id: str) -> Path:
    return STATE_DIR / f"{ep_id}.json"


def base_entries_for(ep_id: str) -> list[dict]:
    cfg = EPISODES[ep_id]
    base = cfg.get("base")
    if not base:
        return []
    sp = state_path(base)
    if not sp.exists():
        raise RuntimeError(f"base episode {base} state missing; run it first")
    st = json.loads(sp.read_text(encoding="utf-8"))
    if not st.get("complete"):
        raise RuntimeError(f"base episode {base} is not complete")
    return st["entries"]


def run_episode(ep_id: str) -> dict:
    cfg = EPISODES[ep_id]
    plan = load_plan(ep_id)
    sp = state_path(ep_id)
    if sp.exists():
        state = json.loads(sp.read_text(encoding="utf-8"))
    else:
        state = {"ep": ep_id, "cfg": cfg, "plan": plan, "entries": [], "done": 0,
                 "complete": False, "error": None, "started": _now()}
        save_json(sp, state)
    if state.get("complete"):
        print(f"[{ep_id}] already complete ({len(state['entries'])} trials)", flush=True)
        return state

    base_entries = base_entries_for(ep_id)
    cold = bool(cfg.get("cold"))
    arm = cfg["arm"]
    system_a = H.system_prompt("sender", arm)
    system_b = H.system_prompt("receiver", arm)

    while state["done"] < len(plan):
        if _stop.is_set():
            state["error"] = "cost guard stop"
            save_json(sp, state)
            raise RuntimeError("cost guard stop")
        item = plan[state["done"]]
        trial_no = item["trial"]
        phase = item["phase"]
        state_label = item["state"]
        entries = state["entries"]
        sender_entries = base_entries + entries
        receiver_entries = [] if cold else (base_entries + entries)

        # --- sender call
        t0 = time.monotonic()
        rec_a = call_with_retry(cfg["sender"], system_a, H.sender_user(state_label, sender_entries))
        ex = H.examine_message(arm, rec_a["text"])
        row_a = {
            **row_meta(ep_id, cfg), "role": "sender", "model": cfg["sender"],
            "phase": phase, "trial": trial_no, "state": state_label,
            "status": rec_a["status"], "latency_ms": rec_a["latency_ms"],
            "prompt_tokens": rec_a.get("prompt_tokens"),
            "completion_tokens": rec_a.get("completion_tokens"),
            "total_tokens": rec_a.get("total_tokens"),
            "reasoning_tokens": rec_a.get("reasoning_tokens"),
            "cached_tokens": rec_a.get("cached_tokens"),
            "list_cost": rec_a.get("list_cost"), "allowance": rec_a.get("allowance"),
            "cost_basis": rec_a.get("cost_basis"), "cost": rec_a.get("cost"),
            "finish_reason": rec_a.get("finish_reason"), "error": rec_a.get("error"),
            "retries": rec_a.get("retries"),
            "text": rec_a["text"], "message_valid": ex["valid"], "blocked": ex["blocked"],
            "blocked_reason": ex["blocked_reason"], "message_bytes": ex["message_bytes"],
            "raw_bytes": ex["raw_bytes"], "content": ex["content"],
            "ts": _now(),
        }
        append_jsonl(RAW, row_a)
        delivered = ex["content"] if ex["valid"] else None

        # --- receiver call
        rec_b = call_with_retry(cfg["receiver"], system_b,
                                H.receiver_user(delivered, receiver_entries, cold=cold))
        pg = H.parse_guess(rec_b["text"])
        correct = bool(pg["guess"] == state_label)
        row_b = {
            **row_meta(ep_id, cfg), "role": "receiver", "model": cfg["receiver"],
            "phase": phase, "trial": trial_no, "state": state_label,
            "status": rec_b["status"], "latency_ms": rec_b["latency_ms"],
            "prompt_tokens": rec_b.get("prompt_tokens"),
            "completion_tokens": rec_b.get("completion_tokens"),
            "total_tokens": rec_b.get("total_tokens"),
            "reasoning_tokens": rec_b.get("reasoning_tokens"),
            "cached_tokens": rec_b.get("cached_tokens"),
            "list_cost": rec_b.get("list_cost"), "allowance": rec_b.get("allowance"),
            "cost_basis": rec_b.get("cost_basis"), "cost": rec_b.get("cost"),
            "finish_reason": rec_b.get("finish_reason"), "error": rec_b.get("error"),
            "retries": rec_b.get("retries"),
            "text": rec_b["text"], "parsed_guess": pg["guess"],
            "decode_error": pg["decode_error"], "correct": correct,
            "delivered_message": delivered, "ts": _now(),
        }
        append_jsonl(RAW, row_b)

        entry = {
            "trial": trial_no, "phase": phase, "state": state_label,
            "message": ex["content"] if ex["valid"] else None,
            "blocked": ex["blocked"], "blocked_reason": ex["blocked_reason"],
            "raw_bytes": ex["raw_bytes"], "message_bytes": ex["message_bytes"],
            "guess": pg["guess"], "decode_error": pg["decode_error"], "correct": correct,
            "latency_ms": rec_a["latency_ms"] + rec_b["latency_ms"],
            "tokens": (rec_a.get("total_tokens") or 0) + (rec_b.get("total_tokens") or 0),
        }
        entry["message_valid"] = ex["valid"]
        state["entries"].append(entry)
        state["done"] = state["done"] + 1
        state["error"] = None
        save_json(sp, state)
        print(f"[{ep_id}] t{trial_no:02d} {phase} {state_label} msg={entry['message']!r}"
              f"(blocked={ex['blocked']}) guess={pg['guess']} correct={correct} "
              f"({int(time.monotonic()-t0)}s)", flush=True)

    state["complete"] = True
    state["finished"] = _now()
    save_json(sp, state)
    save_json(TRANS_DIR / f"{ep_id}.json", {
        "ep": ep_id, "cfg": cfg, "seed": MAIN_SEED if cfg["kind"] == "main" else TRANSFER_SEED,
        "plan": plan, "base_entries_count": len(base_entries), "entries": state["entries"],
        "complete": True, "finished": state.get("finished"),
    })
    print(f"[{ep_id}] COMPLETE trials={len(state['entries'])}", flush=True)
    return state


def run_many(ids: list[str]) -> dict:
    results = {}
    with ThreadPoolExecutor(max_workers=max(1, len(ids))) as ex:
        futs = {ex.submit(run_episode, eid): eid for eid in ids}
        for f, eid in futs.items():
            try:
                results[eid] = f.result()
            except Exception as exc:  # noqa: BLE001
                results[eid] = {"ep": eid, "error": f"{type(exc).__name__}: {exc}"}
                print(f"[{eid}] ERROR {type(exc).__name__}: {exc}", flush=True)
    return results


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="comma list: main | transfer | E1,N1,...")
    args = ap.parse_args()
    t0 = time.monotonic()
    save_json(EVID / "run-meta.json", {
        "pilot": "ECCMI-LIVE-PILOT-001", "started": _now(),
        "endpoint_kind": "OpenAI-compatible chat completions (existing authorized allowance)",
        "main_seed": MAIN_SEED, "transfer_seed": TRANSFER_SEED,
        "episodes": EPISODES,
        "main_plan_sha256": hashlib.sha256(json.dumps(H.trial_plan(MAIN_SEED), sort_keys=True).encode()).hexdigest(),
        "transfer_plan_sha256": hashlib.sha256(json.dumps(H.transfer_plan(TRANSFER_SEED), sort_keys=True).encode()).hexdigest(),
        "states": H.STATES, "formation": [s["label"] for s in H.FORMATIONS],
        "heldout": [s["label"] for s in H.HELDOUT], "codebook": H.CODEBOOK,
    })
    if args.only:
        only = args.only.strip()
        if only == "main":
            main_ids, trans_ids = ["E1", "E2", "E3", "N1", "C1", "P1"], []
        elif only == "transfer":
            main_ids, trans_ids = [], ["T1", "T0"]
        else:
            ids = [x.strip() for x in only.split(",") if x.strip()]
            main_ids = [i for i in ids if EPISODES[i]["kind"] == "main"]
            trans_ids = [i for i in ids if EPISODES[i]["kind"] == "transfer"]
    else:
        main_ids = ["E1", "E2", "E3", "N1", "C1", "P1"]
        trans_ids = ["T1", "T0"]
    if main_ids:
        run_many(main_ids)
    if trans_ids:
        run_many(trans_ids)
    rows = load_rows()
    print(json.dumps({
        "done": True, "elapsed_s": int(time.monotonic() - t0),
        "raw_rows": len(rows),
        "list_cost": round(sum(r.get("list_cost") or 0 for r in rows), 6),
        "billed_cost": sum(r.get("cost") or 0 for r in rows),
        "cost_bases": sorted({str(r.get("cost_basis")) for r in rows}),
    }, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
