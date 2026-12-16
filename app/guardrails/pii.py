"""PII detection and redaction (regex based, no external service needed).

Applied three times: to the user's message before it reaches the LLM or logs,
to every tool result before it goes back to the LLM, and to the final answer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.config import get_settings


def _luhn_ok(number: str) -> bool:
    digits = [int(d) for d in re.sub(r"\D", "", number)]
    if not 13 <= len(digits) <= 19:
        return False
    checksum = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0


# Order matters: longer / more specific patterns first.
_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("PASSWORD", re.compile(r"(?i)\b(?:password|passwd|pwd|passcode|pin)\b\s*(?:is|was|:|=)\s*[\"']?([^\s,;]{3,})")),
    ("EMAIL", re.compile(r"(?i)\b[a-z0-9._%+-]+@([a-z0-9-]+(?:\.[a-z0-9-]+)+)\b")),
    ("CREDIT_CARD", re.compile(r"\b(?:\d[ -]?){12,18}\d\b")),
    ("AADHAAR", re.compile(r"\b[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}\b")),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("PAN", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")),
    ("IFSC", re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")),
    ("BANK_ACCOUNT", re.compile(r"(?i)\b(?:a/?c|acct|account)\s*(?:no\.?|number|#)?\s*[:\-]?\s*(\d{9,18})\b")),
    ("PHONE", re.compile(r"(?<![\w-])(?:\+?91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}\b|(?<![\w-])\+\d{1,3}[\s-]?\(?\d{2,4}\)?[\s-]?\d{3,4}[\s-]?\d{3,4}\b")),
]


@dataclass
class RedactionResult:
    text: str
    found: list[str] = field(default_factory=list)

    @property
    def has_pii(self) -> bool:
        return bool(self.found)


def redact(text: str) -> RedactionResult:
    allowed_domains = get_settings().allowed_email_domains
    found: list[str] = []

    for label, pattern in _PATTERNS:

        def _sub(m: re.Match, label: str = label) -> str:
            if label == "EMAIL" and m.group(1).lower() in allowed_domains:
                return m.group(0)  # company address, e.g. itsupport@northwindlabs.example
            if label == "CREDIT_CARD" and not _luhn_ok(m.group(0)):
                return m.group(0)
            found.append(label)
            if label in {"PASSWORD", "BANK_ACCOUNT"}:  # keep the key word, hide only the value
                start, end = m.span(1)
                s0 = m.start(0)
                return m.group(0)[: start - s0] + f"[REDACTED_{label}]" + m.group(0)[end - s0 :]
            return f"[REDACTED_{label}]"

        text = pattern.sub(_sub, text)

    return RedactionResult(text=text, found=sorted(set(found)))
