import re


# ---------------------------------------------------------------------------
# Compiled regex patterns — defined at module level to avoid recompilation
# on every call. Each pattern is annotated with its matching rationale.
# ---------------------------------------------------------------------------

# Standard email format: local-part @ domain . TLD
# Handles subdomains, plus-addressing, and common special chars in local-part.
_EMAIL_PATTERN = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
    re.IGNORECASE,
)

# North American phone numbers in common formats:
# (555) 123-4567 | 555-123-4567 | 555.123.4567 | +1 555 123 4567
# Optional country code prefix (+1 or 1).
_PHONE_PATTERN = re.compile(
    r"(?:\+?1[\s.\-]?)?"           # optional country code
    r"(?:\(?\d{3}\)?[\s.\-]?)"     # area code, optional parens
    r"\d{3}[\s.\-]?\d{4}",         # 7-digit local number
)

# Credit card numbers: 13–16 digits, optionally separated by spaces or dashes.
# Covers Visa (13/16), Mastercard (16), Amex (15), Discover (16).
# Negative lookbehind/lookahead prevents matching partial account numbers
# embedded in longer digit strings.
_CREDIT_CARD_PATTERN = re.compile(
    r"(?<!\d)"                      # not preceded by a digit
    r"(?:\d{4}[\s\-]?){3}\d{1,4}"  # 3 groups of 4 + 1–4 trailing digits
    r"(?!\d)",                      # not followed by a digit
)

# SSN: 9-digit patterns in the canonical XXX-XX-XXXX format.
# Also matches unformatted 9-digit blocks (no separators) that would otherwise
# pass silently through to the LLM context.
_SSN_PATTERN = re.compile(
    r"(?<!\d)"
    r"(?:\d{3}-\d{2}-\d{4}|\d{9})"  # dashed or raw 9-digit SSN
    r"(?!\d)",
)


_PII_RULES: list[tuple[str, re.Pattern[str], str]] = [
    ("credit_cards", _CREDIT_CARD_PATTERN, "[REDACTED_CREDIT_CARD]"),
    ("ssn", _SSN_PATTERN, "[REDACTED_SSN]"),
    ("emails", _EMAIL_PATTERN, "[REDACTED_EMAIL]"),
    ("phone_numbers", _PHONE_PATTERN, "[REDACTED_PHONE]"),
]


class PIIRedactor:
    """
    Scans and redacts PII from plain text before it enters the LLM pipeline.
    The primary entry point is `redact(text)`, which applies all rules
    sequentially and also returns a summary of what was found.
    """

    def redact_emails(self, text: str) -> str:
        return _EMAIL_PATTERN.sub("[REDACTED_EMAIL]", text)

    def redact_phone_numbers(self, text: str) -> str:
        return _PHONE_PATTERN.sub("[REDACTED_PHONE]", text)

    def redact_credit_cards(self, text: str) -> str:
        return _CREDIT_CARD_PATTERN.sub("[REDACTED_CREDIT_CARD]", text)

    def redact_ssn(self, text: str) -> str:
        return _SSN_PATTERN.sub("[REDACTED_SSN]", text)

    def detect(self, text: str) -> dict:
        """
        Scans text and returns a summary of all PII types found with counts.
        Does NOT modify the text.
        """
        findings: list[dict] = []
        total = 0

        for pii_type, pattern, _ in _PII_RULES:
            matches = pattern.findall(text)
            if matches:
                findings.append({
                    "type": pii_type,
                    "count": len(matches),
                    "examples": [m[:3] + "***" for m in matches[:3]],
                })
                total += len(matches)

        return {
            "pii_found": total > 0,
            "total_count": total,
            "findings": findings,
        }

    def redact(self, text: str) -> str:
        """
        Applies all PII redaction rules sequentially and returns sanitized text.
        Order matters: credit cards are checked before phones to avoid partial
        digit-group matches being consumed by the phone regex first.
        """
        for _, pattern, replacement in _PII_RULES:
            text = pattern.sub(replacement, text)
        return text
