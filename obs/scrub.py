"""Redact secrets and PII from log lines."""
from __future__ import annotations

import re

PATTERNS = [
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("card", re.compile(r"\b(?:\d[ -]?){13,16}\b")),
    ("bearer", re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/=-]{10,}")),
    ("aws_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("password", re.compile(r"(?i)(password|passwd|secret|api[_-]?key)\s*[=:]\s*\S+")),
]


def scrub(line: str) -> str:
    for name, rx in PATTERNS:
        line = rx.sub(lambda m, n=name: f"[REDACTED:{n}]" if n != "password" else f"{m.group(1)}=[REDACTED:password]", line)
    return line
