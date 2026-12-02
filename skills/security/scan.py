#!/usr/bin/env python3
"""Secret and policy scan. CI gate: exit 1 on any finding.

Checks
  * Google / YouTube / OpenAI / GitHub / AWS key shapes
  * private key blocks
  * .env or credential files inside the repo
  * high-entropy strings in source
  * dangerous shell patterns in scripts (rm -rf /, curl | sh)
"""
import math
import os
import re
import sys

PATTERNS = [
    ("google_api_key", re.compile(r"AIza[0-9A-Za-z_\-]{35}")),
    ("youtube_oauth", re.compile(r"ya29\.[0-9A-Za-z_\-]{20,}")),
    ("openai_key", re.compile(r"sk-[A-Za-z0-9]{32,}")),
    ("github_token", re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}")),
    ("aws_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("private_key", re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("bearer_literal", re.compile(r"Authorization['\"]?\s*[:=]\s*['\"]Bearer\s+[A-Za-z0-9\-\._~\+/]{20,}")),
]
BAD_FILES = {".env", ".env.local", "credentials.json", "client_secret.json", "id_rsa"}
BAD_CMD = [re.compile(r"rm\s+-rf\s+/(\s|$)"), re.compile(r"curl[^\n|]*\|\s*(ba)?sh")]
SKIP_DIRS = {".git", "node_modules", "__pycache__", "work", "out", "dist"}


def entropy(s):
    if not s:
        return 0.0
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    return -sum((c / len(s)) * math.log2(c / len(s)) for c in counts.values())


def scan(root="."):
    findings = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            path = os.path.join(dirpath, name)
            if name in BAD_FILES:
                findings.append((path, "credential file in repo", name))
                continue
            if os.path.getsize(path) > 2_000_000:
                continue
            if not name.endswith((".py", ".js", ".ts", ".json", ".md", ".yml", ".yaml", ".sh", ".jsonc", ".txt")):
                continue
            try:
                text = open(path, encoding="utf-8", errors="ignore").read()
            except Exception:
                continue
            for label, rx in PATTERNS:
                for m in rx.finditer(text):
                    findings.append((path, label, m.group(0)[:12] + "..."))
            if os.path.basename(path) != "scan.py":
                for rx in BAD_CMD:
                    for m in rx.finditer(text):
                        findings.append((path, "dangerous shell", m.group(0)[:40]))
            for token in re.findall(r"['\"]([A-Za-z0-9_\-\.]{40,})['\"]", text):
                if entropy(token) > 4.3 and not token.startswith(("http", "sha")):
                    findings.append((path, "high-entropy string", token[:12] + "..."))
    return findings


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    findings = scan(root)
    for path, label, sample in findings:
        print(f"FINDING {label:24} {path}  {sample}")
    print(f"{len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
