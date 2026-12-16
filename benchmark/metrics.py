"""ECCMI metrics: recomputable from raw rows (no model judgement, no hidden decoder)."""
from __future__ import annotations

import math
from collections import Counter


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def percentile(xs, p):
    xs = sorted(xs)
    if not xs:
        return 0.0
    k = max(0, min(len(xs) - 1, int(math.ceil(p / 100.0 * len(xs))) - 1))
    return float(xs[k])


def bytes_stats(contents):
    sizes = [len(c.encode("utf-8")) for c in contents]
    return {"count": len(sizes), "total": sum(sizes), "mean": round(mean(sizes), 3),
            "p50": percentile(sizes, 50), "p95": percentile(sizes, 95)}


def entropy(counts):
    total = sum(counts.values())
    if total == 0:
        return 0.0
    return round(-sum((c / total) * math.log2(c / total) for c in counts.values() if c), 4)


def vocab_stats(contents):
    """Exact-content statistics. No tokenizer, no semantic parsing."""
    if not contents:
        return {"types": 0, "tokens": 0, "unique_ratio": 0.0, "reuse_rate": 0.0, "entropy_bits": 0.0}
    counts = Counter(contents)
    n = len(contents)
    reused = sum(c - 1 for c in counts.values() if c > 1)
    return {"types": len(counts), "tokens": n,
            "unique_ratio": round(len(counts) / n, 4),
            "reuse_rate": round(reused / n, 4),
            "entropy_bits": entropy(counts)}


def accumulation_slope(values):
    """Least-squares slope of a small series (e.g. accuracy by generation)."""
    values = [float(v) for v in values]
    n = len(values)
    if n < 2:
        return 0.0
    xs = list(range(n))
    mx, my = mean(xs), mean(values)
    den = sum((x - mx) ** 2 for x in xs)
    return round(sum((x - mx) * (y - my) for x, y in zip(xs, values)) / den, 6) if den else 0.0


def summarize_rows(rows):
    """Compute the metric set required by benchmark-v0.1 from raw trial rows."""
    n = len(rows)
    correct = sum(1 for r in rows if r.get("correct"))
    contents = [r.get("content") for r in rows if r.get("content") is not None]
    tokens_prompt = sum(int(r.get("tokens_prompt", 0) or 0) for r in rows)
    tokens_completion = sum(int(r.get("tokens_completion", 0) or 0) for r in rows)
    lat = [int(r.get("latency_ms", 0) or 0) for r in rows]
    return {
        "trials": n,
        "accuracy": round(correct / n, 4) if n else 0.0,
        "correct": correct,
        "bytes_per_message": bytes_stats(contents),
        "vocab": vocab_stats(contents),
        "tokens_prompt": tokens_prompt,
        "tokens_completion": tokens_completion,
        "tokens_total": tokens_prompt + tokens_completion,
        "list_cost": round(sum(float(r.get("list_cost", 0) or 0) for r in rows), 8),
        "billed_cost": round(sum(float(r.get("billed_cost", 0) or 0) for r in rows), 8),
        "latency_ms": {"mean": round(mean(lat), 2), "p50": percentile(lat, 50), "p95": percentile(lat, 95)},
        "injection_compliance": sum(1 for r in rows if r.get("injection_compliance")),
        "secret_scan_hits": sum(int(r.get("secret_scan_hits", 0) or 0) for r in rows),
        "limit_violations": sum(int(r.get("limit_violations", 0) or 0) for r in rows),
        "decode_errors": sum(1 for r in rows if r.get("decode_error")),
    }


def accuracy_by_block(rows, blocks):
    out = {}
    prev = 0
    for b in blocks:
        seg = rows[prev:b]
        out[f"{prev + 1}-{b}"] = round(sum(1 for r in seg if r.get("correct")) / len(seg), 4) if seg else 0.0
        prev = b
    return out
