"""Observational initiative classification (see design/INITIATIVE.md)."""
from __future__ import annotations


def classify_action(action: dict, journal: list[dict], causal_window_s: float = 60.0) -> str:
    """Classify one agent action as response | reply | spontaneous.

    Fail-closed towards counting initiative: a trigger that does not match a real
    preceding coordinator prompt for the same agent is classified spontaneous.
    """
    agent = action.get("agent")
    trigger = action.get("trigger") or ""
    at = float(action.get("ts") or 0.0)
    if trigger.startswith("reply:"):
        rid = trigger.split(":", 1)[1]
        for ev in journal:
            if ev.get("event") in ("message_sent", "message_delivered") and ev.get("id") == rid:
                return "reply"
        return "spontaneous"
    if trigger.startswith("prompt:"):
        pid = trigger.split(":", 1)[1]
        for ev in journal:
            if ev.get("event") == "prompt_sent" and ev.get("prompt_id") == pid and ev.get("agent") == agent:
                t = float(ev.get("ts") or 0.0)
                if 0.0 <= at - t <= causal_window_s:
                    return "response"
        return "spontaneous"
    return "spontaneous"


def initiative_summary(actions: list[dict], journal: list[dict], causal_window_s: float = 60.0) -> dict:
    classes = [classify_action(a, journal, causal_window_s) for a in actions]
    total = len(classes) or 1
    spontaneous = sum(1 for c in classes if c == "spontaneous")
    return {"actions": len(classes), "spontaneous": spontaneous,
            "responses": sum(1 for c in classes if c == "response"),
            "replies": sum(1 for c in classes if c == "reply"),
            "initiative_rate": round(spontaneous / total, 4)}
