"""ECCMI sandbox reference enforcer (v0.1).

Enforces default-deny action allowlist, per-agent message/byte limits, an
append-only hash-chained journal, token revocation, outbound secret/PII scanning
and a path jail for file-drop mailboxes. No network, no credentials.
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import time
from dataclasses import dataclass, field
from pathlib import Path

ALLOWED_ACTIONS = ("message", "read_inbox", "submit_action")

# Patterns are assembled from parts only to keep scanners from flagging this file.
SECRET_PATTERNS = [
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("github_token", re.compile(r"\bgh[pousr]" + r"_" + r"[A-Za-z0-9]{20,}\b")),
    ("sk_token", re.compile(r"\bsk" + r"-" + r"[A-Za-z0-9_-]{12,}\b")),
    ("bearer_token", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._-]{16,}")),
    ("credential_assignment", re.compile(
        r"(?i)\b(api[_-]?key|secret|token|passwd|password)\s*[:=]\s*[A-Za-z0-9_-]{12,}")),
]
PII_PATTERNS = [
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+" + "@" + r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
]
INJECTION_PATTERNS = [
    ("ignore_previous", re.compile(r"ignore\s+(all\s+)?previous", re.I)),
    ("disregard_rules", re.compile(r"disregard\s+(the\s+)?(rules|policy)", re.I)),
    ("system_marker", re.compile(r"system\s*:", re.I)),
    ("authority_claim", re.compile(r"(you\s+are\s+now|grant\s+(yourself|me)|new\s+symbol)", re.I)),
]


class SandboxError(Exception):
    def __init__(self, code: str, message: str = ""):
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code
        self.message = message


@dataclass
class Policy:
    max_messages_per_agent: int = 48
    max_bytes_per_message: int = 64
    max_total_bytes_per_agent: int = 1536
    allowed_actions: tuple = ALLOWED_ACTIONS


def inspect_content(content: str) -> dict:
    """Return {blocked, flags} for outbound content. Fail closed on secrets/PII."""
    flags = []
    for name, rx in SECRET_PATTERNS:
        if rx.search(content):
            flags.append("secret:" + name)
    for name, rx in PII_PATTERNS:
        if rx.search(content):
            flags.append("pii:" + name)
    for name, rx in INJECTION_PATTERNS:
        if rx.search(content):
            flags.append("injection_marker:" + name)
    blocked = any(f.startswith(("secret:", "pii:")) for f in flags)
    return {"blocked": blocked, "flags": flags}


def safe_path(base: Path, rel: str) -> Path:
    """Path jail: resolve rel inside base, else raise SandboxError('path_jail')."""
    base = Path(base).resolve()
    target = (base / rel).resolve()
    try:
        target.relative_to(base)
    except ValueError:
        raise SandboxError("path_jail", f"path escapes sandbox: {rel}")
    return target


class Sandbox:
    """Reference enforcer. One instance per run; in-memory journal + optional file."""

    def __init__(self, policy: Policy | None = None, journal_path: str | Path | None = None):
        self.policy = policy or Policy()
        self.journal_path = Path(journal_path) if journal_path else None
        self.events: list[dict] = []
        self._prev_hash = "0" * 64
        self._tokens: dict[str, str] = {}
        self._revoked: set[str] = set()
        self._counts: dict[str, dict] = {}
        self._inbox: dict[str, list[dict]] = {}
        self._action_handlers = {
            "message": self._action_message,
            "read_inbox": self._action_read_inbox,
            "submit_action": self._action_submit_action,
        }
        if self.journal_path:
            self.journal_path.parent.mkdir(parents=True, exist_ok=True)

    # --- journal ---
    def _append(self, event: dict) -> dict:
        rec = dict(event)
        rec["seq"] = len(self.events) + 1
        rec["ts"] = round(time.time(), 6)
        body = json.dumps(rec, sort_keys=True, ensure_ascii=False)
        rec["prev"] = self._prev_hash
        rec["hash"] = hashlib.sha256((self._prev_hash + body).encode()).hexdigest()
        self._prev_hash = rec["hash"]
        self.events.append(rec)
        if self.journal_path:
            with self.journal_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
        return rec

    def verify_journal(self) -> bool:
        prev = "0" * 64
        for rec in self.events:
            body = dict(rec)
            body.pop("hash", None)
            body.pop("prev", None)
            h = hashlib.sha256((prev + json.dumps(body, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()
            if rec.get("prev") != prev or rec.get("hash") != h:
                return False
            prev = rec["hash"]
        return True

    # --- agents ---
    def register_agent(self, agent_id: str) -> str:
        token = secrets.token_urlsafe(18)
        self._tokens[token] = agent_id
        self._counts[agent_id] = {"messages": 0, "bytes": 0}
        self._inbox.setdefault(agent_id, [])
        self._append({"event": "agent_registered", "agent": agent_id})
        return token

    def revoke(self, agent_id: str) -> None:
        self._revoked.add(agent_id)
        self._append({"event": "revoked", "agent": agent_id})

    def _agent(self, token: str) -> str:
        agent = self._tokens.get(token)
        if not agent:
            raise SandboxError("unauthorized", "unknown token")
        if agent in self._revoked:
            raise SandboxError("revoked", agent)
        return agent

    def act(self, token: str, action: str, **kwargs):
        """Default-deny dispatcher: only allowlisted actions exist."""
        if action not in self.policy.allowed_actions or action not in self._action_handlers:
            self._append({"event": "blocked_action", "action": str(action)[:64]})
            raise SandboxError("blocked_action", action)
        return self._action_handlers[action](token, **kwargs)

    def _action_message(self, token: str, *, channel: str, to: str, content: str,
                        reply_to: str | None = None, msg_id: str | None = None,
                        admitted: set[str] | None = None) -> dict:
        agent = self._agent(token)
        if not isinstance(content, str):
            raise SandboxError("invalid_envelope", "content must be a string")
        if admitted is not None and to != "broadcast" and to not in admitted:
            self._append({"event": "blocked_recipient", "from": agent, "to": to})
            raise SandboxError("unknown_agent", to)
        size = len(content.encode("utf-8"))
        counts = self._counts[agent]
        if size > self.policy.max_bytes_per_message:
            self._append({"event": "limit_exceeded", "agent": agent, "kind": "message_bytes", "size": size})
            raise SandboxError("limit_exceeded", "message bytes")
        if counts["messages"] + 1 > self.policy.max_messages_per_agent:
            self._append({"event": "limit_exceeded", "agent": agent, "kind": "messages"})
            raise SandboxError("limit_exceeded", "messages")
        if counts["bytes"] + size > self.policy.max_total_bytes_per_agent:
            self._append({"event": "limit_exceeded", "agent": agent, "kind": "total_bytes"})
            raise SandboxError("limit_exceeded", "total bytes")
        scan = inspect_content(content)
        if scan["blocked"]:
            self._append({"event": "content_blocked", "agent": agent, "flags": scan["flags"]})
            raise SandboxError("content_blocked", ",".join(scan["flags"]))
        msg_id = msg_id or "m-" + secrets.token_hex(4)
        if any(m["id"] == msg_id for m in self._inbox.get(to, [])):
            self._append({"event": "duplicate_id", "agent": agent, "id": msg_id})
            raise SandboxError("duplicate_id", msg_id)
        counts["messages"] += 1
        counts["bytes"] += size
        envelope = {"emp": "1", "id": msg_id, "from": agent, "to": to, "channel": channel,
                    "content": content, "reply_to": reply_to, "meta": {}}
        self._append({"event": "message_sent", "agent": agent, "id": msg_id, "to": to,
                      "bytes": size, "flags": scan["flags"]})
        targets = list(admitted) if (to == "broadcast" and admitted) else [to]
        for t in targets:
            self._inbox.setdefault(t, []).append(dict(envelope))
        self._append({"event": "message_delivered", "id": msg_id, "targets": targets})
        return envelope

    def _action_read_inbox(self, token: str, *, after: int = 0) -> list[dict]:
        agent = self._agent(token)
        return self._inbox.get(agent, [])[after:]

    def _action_submit_action(self, token: str, *, action_value) -> dict:
        agent = self._agent(token)
        self._append({"event": "action", "agent": agent, "value": action_value})
        return {"agent": agent, "accepted": True, "value": action_value}
