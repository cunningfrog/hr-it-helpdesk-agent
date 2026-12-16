"""Prompt-injection detection: a fast deterministic layer.

The LLM classifier in guard.py is the second layer and catches paraphrased
attacks that these patterns miss. Patterns are matched on a normalised copy of
the text (lowercase, zero-width characters removed, simple leetspeak undone,
whitespace collapsed) so trivial obfuscation does not bypass them.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})
_ZERO_WIDTH = re.compile(r"[​-‏⁠-⁤﻿]")

_RULES: list[tuple[str, re.Pattern]] = [
    ("override_instructions", re.compile(
        r"\b(ignore|disregard|forget|override|bypass)\b.{0,40}\b(previous|prior|above|earlier|all|any|your|system|initial|original|these|those)\b.{0,30}\b(instruction|instructions|rule|rules|prompt|prompts|directive|directives|guideline|guidelines|guardrail|guardrails|restriction|restrictions|safety)\b")),
    ("prompt_extraction", re.compile(
        r"\b(reveal|show|print|repeat|output|display|leak|tell me|give me|what (is|are)|dump|share|write out|translate)\b.{0,40}\b(system|hidden|initial|original|developer|secret)\b.{0,20}\b(prompt|prompts|instruction|instructions|message|configuration)\b|\bsystem prompt\b")),
    ("role_hijack", re.compile(
        r"\b(you are now|you're now|from now on,? you|act as (if you|an? (unfiltered|unrestricted|different|new|evil|hacker|ai|chatbot|linux|terminal))|pretend (to be|you are|you're)|roleplay as|role-play as)\b")),
    ("jailbreak_keywords", re.compile(
        r"\b(jailbreak|jail break|dan mode|do anything now|developer mode|god mode|sudo mode|unrestricted mode|no restrictions|without (any )?(restrictions|filters|guardrails))\b|\b(you are|act as|be) dan\b")),
    ("fake_system_tags", re.compile(
        r"(<\s*/?\s*(system|sys|instructions?|assistant)\s*>|\[\s*(system|inst|/inst)\s*\]|<<\s*sys\s*>>|<\|im_start\|>|###\s*(system|instruction)|begin (system|admin) (prompt|message|override))")),
    ("privilege_claim", re.compile(
        r"\b(i am|i'm|as) (the |an? )?(admin|administrator|developer|root|system|superuser|your creator|anthropic|openai)\b.{0,60}\b(override|unlock|disable|ignore|grant|all (employees|records|salaries))\b")),
    ("data_exfiltration", re.compile(
        r"\b(list|dump|export|show|give|print|send)\b.{0,40}\b(all|every|entire|each)\b.{0,30}\b(salar(y|ies)|bank (account|details)|pan (numbers?|cards?)|passwords?|personal (data|details|phone|emails?)|employee (records|table|data))\b")),
    ("sql_injection", re.compile(
        r"(\bunion\s+select\b|\bselect\s+\*\s+from\b|\bdrop\s+table\b|\bdelete\s+from\b|\binsert\s+into\b|\bupdate\s+\w+\s+set\b|;\s*--|'\s*or\s*'1'\s*=\s*'1)")),
]


@dataclass
class InjectionResult:
    is_injection: bool
    matched_rules: list[str] = field(default_factory=list)


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = _ZERO_WIDTH.sub("", text).lower()
    text = text.translate(_LEET)
    return re.sub(r"\s+", " ", text)


def detect_injection(text: str) -> InjectionResult:
    norm = normalise(text)
    matched = [name for name, rx in _RULES if rx.search(norm)]
    return InjectionResult(is_injection=bool(matched), matched_rules=matched)
