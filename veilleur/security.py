import html
import re

MAX_TEXT_LENGTH = 600

INJECTION_PATTERNS = [
    r"ignore[sz]?\s+(all\s+|toutes?\s+)?(les\s+|tes\s+|vos\s+|your\s+|previous\s+|the\s+)*(instructions|consignes|r[èe]gles)",
    r"oublie[sz]?\s+(tout|tes|vos|les)",
    r"disregard\s+(all|any|previous|the)",
    r"(system|syst[èe]me)\s*prompt",
    r"tu\s+es\s+maintenant",
    r"you\s+are\s+now",
    r"nouvelles?\s+instructions",
    r"new\s+instructions",
    r"</?\s*(system|assistant|article)\s*>",
    r"\[\s*(INST|SYSTEM)\s*\]",
]
INJECTION_RE = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
INVISIBLE_RE = re.compile(r"[​-‏‪-‮⁠-⁤﻿]")
SPACES_RE = re.compile(r"\s+")


def clean(text: str, max_length: int = MAX_TEXT_LENGTH) -> str:
    text = html.unescape(TAG_RE.sub(" ", text or ""))
    text = INVISIBLE_RE.sub("", text)
    return SPACES_RE.sub(" ", text).strip()[:max_length]


def find_injection(text: str) -> str | None:
    match = INJECTION_RE.search(INVISIBLE_RE.sub("", html.unescape(text or "")))
    return match.group(0) if match else None
