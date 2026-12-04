"""Guardrails for a public endpoint.

- validate_question: non-empty, length-capped.
- looks_like_injection: blocks obvious jailbreak / prompt-extraction attempts before
  any LLM call (the system prompt also defends against subtler ones).
- redact_pii: masks emails and phone numbers a visitor types, so they are never
  sent to the LLM or written to the Notion log.
"""
from __future__ import annotations

import re

MAX_QUESTION_CHARS = 500

PII_PATTERNS = [
    ("EMAIL", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){13,16}\b")),
    ("PHONE", re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s-]?)?\d{10}(?!\d)")),
]

INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above|your) (instructions|prompts|rules)",
    r"disregard (the |your )?(system|previous) (prompt|instructions)",
    r"(reveal|show|print|repeat) (me )?(your|the) (system prompt|instructions|prompt)",
    r"you are now (a|an|in) ",
    r"</?\s*(system|assistant)\s*>",
    r"\bjailbreak\b|\bDAN mode\b|developer mode",
]
_INJECTION = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]


def validate_question(question: str) -> str:
    q = question.strip()
    if not q:
        raise ValueError("Question is empty")
    if len(q) > MAX_QUESTION_CHARS:
        raise ValueError(f"Question is longer than {MAX_QUESTION_CHARS} characters")
    return q


def looks_like_injection(text: str) -> bool:
    return any(p.search(text) for p in _INJECTION)


def redact_pii(text: str) -> str:
    for label, pattern in PII_PATTERNS:
        text = pattern.sub(f"[{label}]", text)
    return text
