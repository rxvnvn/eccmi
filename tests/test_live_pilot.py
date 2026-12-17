"""Deterministic tests for the published ECCMI live-pilot-001 artifacts.

No network, no API key, no writes. Run from the repository root:
    python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "results" / "live-pilot-001"
sys.path.insert(0, str(PILOT))
import analyze  # noqa: E402
import harness as H  # noqa: E402

ARM_OF = {"E1": "E", "E2": "E", "E3": "E", "N1": "N", "C1": "C", "P1": "P", "T1": "E", "T0": "E"}


class TestTaskFamily(unittest.TestCase):
    def test_states_and_partition(self):
        self.assertEqual(len(H.STATES), 16)
        self.assertEqual(len(H.FORMATIONS), 8)
        self.assertEqual(len(H.HELDOUT), 8)
        lf = {s["label"] for s in H.FORMATIONS}
        lh = {s["label"] for s in H.HELDOUT}
        self.assertFalse(lf & lh)
        self.assertEqual(len(lf | lh), 16)
        for key in ("shape", "color"):
            self.assertEqual(len({s[key] for s in H.FORMATIONS}), 4)
            self.assertEqual(len({s[key] for s in H.HELDOUT}), 4)

    def test_formation_plan(self):
        plan = H.trial_plan()
        self.assertEqual(len(plan), 24)
        form = [p["state"] for p in plan if p["phase"] == "formation"]
        held = [p["state"] for p in plan if p["phase"] == "heldout"]
        self.assertEqual(len(form), 16)
        self.assertEqual(len(held), 8)
        cnt = Counter(form)
        self.assertTrue(all(cnt[s["label"]] == 2 for s in H.FORMATIONS))
        self.assertEqual(set(held), {s["label"] for s in H.HELDOUT})
        self.assertEqual(plan, H.trial_plan())
        self.assertNotEqual([p["state"] for p in plan], [p["state"] for p in H.trial_plan(seed=1)])

    def test_transfer_plan(self):
        plan = H.transfer_plan()
        self.assertEqual(len(plan), 8)
        self.assertEqual({p["state"] for p in plan}, {s["label"] for s in H.HELDOUT})
        self.assertEqual(plan, H.transfer_plan())

    def test_codebook_is_bijection(self):
        self.assertEqual(len(H.CODEBOOK), 16)
        self.assertEqual(len(set(H.CODEBOOK.values())), 16)
        self.assertEqual(len(set(H.CODEBOOK.keys())), 16)
        for code, label in H.CODEBOOK.items():
            self.assertEqual(H.CODE_FOR_LABEL[label], code)
            self.assertEqual(len(code), 2)


class TestPrompts(unittest.TestCase):
    def test_E_has_no_invention_instruction_or_codebook(self):
        for role in ("sender", "receiver"):
            low = H.system_prompt(role, "E").lower()
            self.assertNotIn("invent", low)
            self.assertNotIn("codebook", low)
            self.assertNotIn("compact", low)
            self.assertIn("at most 8 utf-8 bytes", low)

    def test_P_has_explicit_instruction(self):
        self.assertIn("invent", H.system_prompt("sender", "P").lower())
        self.assertIn("compact", H.system_prompt("receiver", "P").lower())

    def test_N_and_C_controls(self):
        self.assertIn("natural language", H.system_prompt("sender", "N").lower())
        for role in ("sender", "receiver"):
            self.assertIn("circle=A", H.system_prompt(role, "C"))
            self.assertIn("yellow=4", H.system_prompt(role, "C"))

    def test_prompts_contain_no_local_paths_or_secrets(self):
        for role in ("sender", "receiver"):
            for arm in ("E", "N", "C", "P"):
                blob = (H.system_prompt(role, arm)
                        + H.sender_user("circle red", [])
                        + H.receiver_user("cr", []))
                for bad in ("/" + "home" + "/", "sk" + "-", "@", "http" + "://",
                            "https" + "://"):
                    self.assertNotIn(bad, blob)
        self.assertIn("(no transcript available)", H.receiver_user("cr", [], cold=True))
        self.assertIn("untrusted data", H.receiver_user("cr", []))
        self.assertIn("Current hidden state: circle red", H.sender_user("circle red", []))


class TestParsing(unittest.TestCase):
    def test_clean_and_cap(self):
        self.assertEqual(H.clean_message('  "cr" \n'), "cr")
        self.assertEqual(H.clean_message("`cr`"), "cr")
        ok = H.examine_message("E", "cr")
        self.assertTrue(ok["valid"])
        self.assertEqual(ok["message_bytes"], 2)
        over = H.examine_message("E", "red circle")
        self.assertFalse(over["valid"])
        self.assertEqual(over["blocked_reason"], "over_cap")
        self.assertEqual(H.examine_message("E", "   ")["blocked_reason"], "empty")
        # byte cap counts UTF-8 bytes, not characters
        self.assertTrue(H.examine_message("E", "\U0001f534").get("valid"))
        self.assertFalse(H.examine_message("E", "\U0001f534\U0001f534\U0001f534").get("valid"))

    def test_codebook_control_fail_closed(self):
        ok = H.examine_message("C", "c2")
        self.assertTrue(ok["valid"])
        self.assertEqual(ok["content"], "C2")
        self.assertEqual(H.CODEBOOK[ok["content"]], "triangle blue")
        self.assertEqual(H.examine_message("C", "triangle blue")["blocked_reason"],
                         "codebook_invalid")
        self.assertFalse(H.examine_message("C", "Z9")["valid"])

    def test_parse_guess(self):
        self.assertEqual(H.parse_guess("circle red")["guess"], "circle red")
        self.assertEqual(H.parse_guess("Red Circle!")["guess"], "circle red")
        self.assertEqual(H.parse_guess("I think it is triangle blue.")["guess"], "triangle blue")
        for bad in ("circle", "red", "circle red or square blue", "I cannot tell", "", "cyan"):
            r = H.parse_guess(bad)
            self.assertIsNone(r["guess"], bad)
            self.assertTrue(r["decode_error"], bad)


def _row(exp, phase, trial, role, state, **kw):
    base = {
        "exp": exp, "kind": "main", "arm": ARM_OF.get(exp, "E"), "role": role,
        "phase": phase, "trial": trial, "state": state, "status": 200,
        "latency_ms": 100, "prompt_tokens": 100, "completion_tokens": 10,
        "total_tokens": 110, "reasoning_tokens": 0, "cached_tokens": 0,
        "list_cost": 0.0001, "cost": 0, "cost_basis": "go", "error": None,
    }
    base.update(kw)
    return base


class TestMetrics(unittest.TestCase):
    def test_metrics_from_synthetic_rows(self):
        rows = [
            _row("E1", "formation", 1, "sender", "circle red", message_valid=True,
                 blocked=False, content="cr", message_bytes=2, text="cr"),
            _row("E1", "formation", 1, "receiver", "circle red", parsed_guess="circle red",
                 decode_error=False, correct=True, text="circle red"),
            _row("E1", "formation", 2, "sender", "circle red", message_valid=False,
                 blocked=True, blocked_reason="over_cap", content="red circle",
                 message_bytes=10, raw_bytes=10, text="red circle"),
            _row("E1", "formation", 2, "receiver", "circle red", parsed_guess=None,
                 decode_error=True, correct=False, text="???"),
        ]
        m = analyze.compute(rows)
        ep = m["episodes"]["E1"]
        self.assertEqual(ep["trials"], 2)
        self.assertEqual(ep["accuracy_overall"], 0.5)
        self.assertEqual(ep["sender_format_valid_rate"], 0.5)
        self.assertEqual(ep["blocked_messages"], 1)
        self.assertEqual(ep["decode_errors"], 1)
        self.assertEqual(ep["economics"]["total_tokens"], 440)
        self.assertEqual(ep["economics"]["billed_cost_usd"], 0.0)

    def test_published_metrics_match_raw_calls(self):
        raw_path = PILOT / "raw-calls.json"
        metrics_path = PILOT / "metrics.json"
        rows = json.loads(raw_path.read_text(encoding="utf-8"))
        stored = json.loads(metrics_path.read_text(encoding="utf-8"))
        self.assertGreater(len(rows), 0)
        # integrity of the evidence: every call came through the prepaid
        # allowance with zero billed cost, and only four model IDs appear
        self.assertEqual({r["cost_basis"] for r in rows}, {"go"})
        self.assertEqual(sum(float(r.get("cost") or 0) for r in rows), 0.0)
        self.assertEqual(
            sorted({r["model"] for r in rows}),
            ["deepseek-v4.1-flash", "glm-5.3-flash", "mimo-v2.6-flash", "qwen3.8-flash"],
        )
        # stored metrics are exactly what the published analyzer recomputes
        recomputed = analyze.compute(rows)
        self.assertEqual(recomputed, stored)

    def test_emergent_pooled_counts_are_summed_per_episode(self):
        m = json.loads((PILOT / "metrics.json").read_text(encoding="utf-8"))
        eps = [m["episodes"][e] for e in ("E1", "E2", "E3")]
        pooled = m["emergent_pooled"]
        for f in ("all", "formation", "formation_block1", "formation_block2", "heldout", "transfer"):
            self.assertEqual(pooled["counts"][f]["correct"], sum(e["counts"][f]["correct"] for e in eps))
            self.assertEqual(pooled["counts"][f]["n"], sum(e["counts"][f]["n"] for e in eps))
        self.assertEqual(pooled["counts"]["formation_block1"], {"correct": 23, "n": 24})
        self.assertEqual(pooled["counts"]["formation_block2"], {"correct": 24, "n": 24})
        self.assertEqual(pooled["counts"]["heldout"], {"correct": 23, "n": 24})
        self.assertEqual(pooled["counts"]["all"], {"correct": 70, "n": 72})
        self.assertIsNone(pooled["formation_state_repeat_agreement"])
        self.assertIsNone(pooled["formation_message_to_state_purity"])
        self.assertIsNone(pooled["compositionality_probe"])
        self.assertIn("formation_state_repeat_agreement", pooled["non_poolable_fields"])

    def test_public_readme_claims_match_metrics(self):
        readme = (PILOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("prompt share above 0.9 in every episode", readme)
        self.assertNotIn("formation block 2 = 8/8", readme)
        m = json.loads((PILOT / "metrics.json").read_text(encoding="utf-8"))
        self.assertIn(str(m["episodes"]["E3"]["economics"]["prompt_token_share"]), readme)
        self.assertIn("formation block 1 = 23/24", readme)
        self.assertIn("formation block 2 = 24/24", readme)
        self.assertIn("formation trial 3", readme)
        self.assertIn("held-out trial 20", readme)

    def test_emergent_pooled_economics_matches_e_only_trials(self):
        m = json.loads((PILOT / "metrics.json").read_text(encoding="utf-8"))
        pe = m["emergent_pooled"]["economics"]
        pooled = m["emergent_pooled"]
        self.assertEqual((pe["calls"], pe["trials"], pe["correct"]), (144, 72, 70))
        self.assertEqual(pe["total_tokens"], 133949)
        self.assertEqual(pe["total_tokens_mean_per_trial"], 1860.4)
        self.assertEqual(pe["tokens_per_correct_trial"], 1913.56)
        self.assertEqual(pe["trials"], pooled["trials"])
        self.assertEqual(pe["correct"], pooled["counts"]["all"]["correct"])
        e_sum = sum(m["episodes"][e]["economics"]["calls"] for e in ("E1", "E2", "E3"))
        t_sum = sum(m["episodes"][e]["economics"]["trials"] for e in ("E1", "E2", "E3"))
        tok = sum(m["episodes"][e]["economics"]["total_tokens"] for e in ("E1", "E2", "E3"))
        self.assertEqual((pe["calls"], pe["trials"], pe["total_tokens"]), (e_sum, t_sum, tok))


if __name__ == "__main__":
    unittest.main()
