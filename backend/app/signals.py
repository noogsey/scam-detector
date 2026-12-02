"""Hand-written red-flag rules.

These don't decide the verdict (the ML model does), they explain *why* a message
looks risky in words a non-technical person understands.
"""

import re

from app.schemas import RedFlag

_RULES: list[tuple[str, str, re.Pattern[str]]] = [
    ("link", "Contains a link", re.compile(r"\b(?:https?://|www\.)\S+", re.I)),
    (
        "short_link",
        "Uses a link shortener that hides the real destination",
        re.compile(r"\b(?:bit\.ly|tinyurl\.com|t\.co|goo\.gl|ow\.ly|is\.gd|rb\.gy|cutt\.ly)/\S*", re.I),
    ),
    (
        "urgency",
        "Pressures you to act fast",
        re.compile(r"\b(?:urgent|immediately|act now|right away|within 24 ?hours|expires? (?:today|soon)|final (?:notice|warning)|last chance)\b", re.I),
    ),
    (
        "prize",
        "Promises a prize, reward or free money",
        re.compile(r"\b(?:you(?:'ve| have)? won|winner|claim (?:your|now)|free (?:gift|prize|cash|money)|selected to receive|congratulations)\b", re.I),
    ),
    (
        "money",
        "Mentions money or payment",
        re.compile(r"(?:[$£€]\s?\d[\d,.]*|\b\d[\d,.]*\s?(?:dollars|pounds|euros|usd|gbp)\b)", re.I),
    ),
    (
        "payment_method",
        "Asks for gift cards, crypto or wire transfer (common in scams)",
        re.compile(r"\b(?:gift ?cards?|itunes|google play card|bitcoin|crypto|usdt|wire transfer|western union|moneygram|zelle)\b", re.I),
    ),
    (
        "credentials",
        "Asks for codes, passwords or personal details",
        re.compile(r"\b(?:verification code|one[- ]time (?:code|password)|otp|pin|password|social security|ssn|bank details|card number|login details|verify your (?:account|identity))\b", re.I),
    ),
    (
        "account_threat",
        "Threatens your account, package or legal trouble",
        re.compile(r"\b(?:account (?:has been |will be )?(?:suspended|locked|closed|blocked)|unusual (?:activity|sign-?in)|package (?:could not|couldn't) be delivered|arrest warrant|legal action)\b", re.I),
    ),
    (
        "call_or_text",
        "Asks you to call or text a number",
        re.compile(r"\b(?:call|text|reply|txt)\b[^.\n]{0,30}?\b\+?\d[\d\s-]{4,}\d\b", re.I),
    ),
]


def find_red_flags(text: str) -> list[RedFlag]:
    flags: list[RedFlag] = []
    for code, label, pattern in _RULES:
        match = pattern.search(text)
        if match:
            flags.append(RedFlag(code=code, label=label, evidence=match.group(0).strip()[:80]))
    return flags
