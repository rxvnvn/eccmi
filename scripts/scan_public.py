#!/usr/bin/env python3
"""Clean-room scanner for the ECCMI public tree.

Blocks host-local absolute paths, e-mail addresses, credential patterns,
secret/raw-log file names, IPv4 addresses, issue references, hidden control
characters and non-Latin (Cyrillic) text. Binary, oversized, unreadable,
non-UTF-8 and symlinked entries fail closed.

Patterns are assembled from parts so this file does not contain the literals it
forbids. Exit code 0 = clean, 1 = findings.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

J = "".join

BANNED_SUBSTRINGS = [
    ("abs_home", J(["/", "ho", "me", "/"])),
    ("abs_users", J(["/", "Us", "ers", "/"])),
    ("abs_users_lower", J(["/", "us", "ers", "/"])),
    ("abs_users_win", J(["C:", "\\", "Us", "ers", "\\"])),
    ("abs_root", J(["/", "ro", "ot", "/"])),
    ("abs_tmp", J(["/", "tm", "p", "/"])),
    ("abs_etc", J(["/", "et", "c", "/"])),
    ("abs_opt", J(["/", "op", "t", "/"])),
    ("abs_srv", J(["/", "sr", "v", "/"])),
    ("abs_varlog", J(["/", "va", "r/", "lo", "g/"])),
    ("abs_mnt", J(["/", "mn", "t", "/"])),
    ("home_tilde", J(["~", "/"])),
]

BANNED_RE = [
    ("email", re.compile(r"[A-Za-z0-9._%+-]+" + "@" + r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("sk_token", re.compile(r"\bsk" + "-" + r"[A-Za-z0-9_-]{12,}\b")),
    ("github_token", re.compile(r"\bgh[pousr]" + "_" + r"[A-Za-z0-9]{20,}\b")),
    ("github_pat", re.compile(r"\bgithub" + "_pat_" + r"[A-Za-z0-9_]{20,}\b")),
    ("aws_key", re.compile(r"\b(?:AKIA|ASIA)" + "[0-9A-Z]{16}\\b")),
    ("google_api_key", re.compile(r"\bAIza" + "[0-9A-Za-z_-]{20,}\\b")),
    ("slack_token", re.compile(r"\bxox" + "[baprs]-" + r"[A-Za-z0-9-]{10,}\b")),
    ("private_key_block", re.compile(r"-----BEGIN " + "[A-Z ]*" + "PRIVATE KEY-----")),
    ("bearer_token", re.compile(r"(?i)\bbearer" + r"\s+[A-Za-z0-9._-]{16,}")),
    ("quoted_secret_assignment",
     re.compile(r"(?i)\b(api[_-]?key|secret|token|passwd|password|pwd)" + r"\s*[:=]\s*[\"']" + r"[A-Za-z0-9_\-./+=]{12,}[\"']")),
    ("unquoted_secret_assignment",
     re.compile(r"(?i)\b(api[_-]?key|secret|token|passwd|password|pwd)" + r"\s*[:=]\s*" + r"[A-Za-z0-9_\-+=]{20,}\b")),
    ("basic_auth_url", re.compile(r"https?://" + r"[^/\s:@]+:[^/\s@]+" + "@")),
    ("ipv4", re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")),
    ("issue_ref", re.compile(r"\bissues?" + r"\s*#\s*\d+")),
    ("cyrillic", re.compile(r"[\u0400-\u04FF]")),
    ("hidden_unicode", re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")),
]

SECRET_FILENAMES = {
    ".env", "id_rsa", "id_ed25519", "id_ecdsa", "credentials.json", "secrets.json",
    ".netrc", ".npmrc", ".pypirc", "kubeconfig", "wallet.dat",
}
SECRET_SUFFIXES = (
    ".pem", ".key", ".p12", ".pfx", ".log", ".jsonl", ".db", ".sqlite",
    ".sqlite3", ".bak", ".tar", ".tgz", ".zip", ".gz", ".pyc",
)
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache"}
MAX_BYTES = 400_000


def scan_text(text: str, rel: str) -> list[dict]:
    findings: list[dict] = []
    for i, line in enumerate(text.splitlines(), 1):
        low = line.lower()
        for name, needle in BANNED_SUBSTRINGS:
            if needle.lower() in low:
                findings.append({"path": rel, "line": i, "kind": name})
        for name, rx in BANNED_RE:
            if rx.search(line):
                findings.append({"path": rel, "line": i, "kind": name})
    return findings


def scan_tree(root: Path) -> list[dict]:
    root = Path(root).resolve()
    findings: list[dict] = []
    if not root.is_dir():
        return [{"path": str(root), "line": 0, "kind": "missing_root"}]
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if any(part in SKIP_DIRS for part in p.relative_to(root).parts):
            continue
        if p.is_symlink():
            findings.append({"path": rel, "line": 0, "kind": "symlink"})
            continue
        if p.is_dir():
            continue
        low_name = p.name.lower()
        if low_name in SECRET_FILENAMES or low_name.endswith(SECRET_SUFFIXES):
            findings.append({"path": rel, "line": 0, "kind": "secret_filename"})
            continue
        try:
            data = p.read_bytes()
        except OSError:
            findings.append({"path": rel, "line": 0, "kind": "unreadable"})
            continue
        if len(data) > MAX_BYTES:
            findings.append({"path": rel, "line": 0, "kind": "oversize_for_scan"})
            continue
        if b"\x00" in data[:4096]:
            findings.append({"path": rel, "line": 0, "kind": "binary_file"})
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            findings.append({"path": rel, "line": 0, "kind": "non_utf8"})
            continue
        findings.extend(scan_text(text, rel))
    return sorted(findings, key=lambda f: (f["path"], f["line"], f["kind"]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="ECCMI clean-room scanner")
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--json", dest="json_out", default=None)
    args = ap.parse_args(argv)
    findings = scan_tree(Path(args.root))
    for f in findings:
        print(f"{f['path']}:{f['line']}: {f['kind']}")
    print(f"findings={len(findings)}")
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps({"root": str(Path(args.root).resolve()), "findings": findings,
                        "count": len(findings)}, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
