import re
from dataclasses import dataclass, field
from typing import TypedDict


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RequiredClause:
    """
    Represents a clause that must be present in a compliant document.
    `patterns` are tried in order; a match on any one is sufficient.
    Using multiple patterns per clause handles varied legal phrasing
    (e.g. "Governing Law" vs "Choice of Law").
    """
    name: str
    patterns: list[str]
    description: str


@dataclass(frozen=True)
class BannedKeyword:
    """
    Represents a keyword whose presence indicates a compliance violation.
    `pattern` is a word-boundary-anchored regex to avoid false positives
    (e.g. "api_key" should not match "api_keys_management").
    """
    keyword: str
    pattern: str
    description: str


class ComplianceResult(TypedDict):
    compliant: bool
    violations: list[str]


# ---------------------------------------------------------------------------
# Rule definitions — extend these lists to add new rules without touching logic
# ---------------------------------------------------------------------------

_REQUIRED_CLAUSES: list[RequiredClause] = [
    RequiredClause(
        name="Governing Law",
        patterns=[r"governing law", r"choice of law", r"applicable law"],
        description="Document must specify the governing jurisdiction.",
    ),
    RequiredClause(
        name="Confidentiality",
        patterns=[r"confidentiality", r"non-disclosure", r"nda"],
        description="Document must include a confidentiality or NDA clause.",
    ),
    RequiredClause(
        name="Termination",
        patterns=[r"termination", r"term and termination", r"right to terminate"],
        description="Document must define termination conditions.",
    ),
    RequiredClause(
        name="Limitation of Liability",
        patterns=[r"limitation of liability", r"limit(?:ed)? liability", r"liability cap"],
        description="Document must cap or address liability exposure.",
    ),
    RequiredClause(
        name="Dispute Resolution",
        patterns=[r"dispute resolution", r"arbitration", r"mediation"],
        description="Document must define how disputes are resolved.",
    ),
]

_BANNED_KEYWORDS: list[BannedKeyword] = [
    BannedKeyword(
        keyword="password",
        pattern=r"\bpassword\b",
        description="Plain-text passwords must not appear in documents.",
    ),
    BannedKeyword(
        keyword="private_key",
        pattern=r"\bprivate[_\s]key\b",
        description="Private cryptographic keys must not be embedded in documents.",
    ),
    BannedKeyword(
        keyword="api_key",
        pattern=r"\bapi[_\s]key\b",
        description="API keys must not appear in document content.",
    ),
    BannedKeyword(
        keyword="secret",
        pattern=r"\bsecret\b",
        description="The word 'secret' may indicate a hardcoded credential.",
    ),
    BannedKeyword(
        keyword="access_token",
        pattern=r"\baccess[_\s]token\b",
        description="Access tokens must not be embedded in documents.",
    ),
]


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class ComplianceRulesEngine:
    """
    Evaluates document text against required clauses and banned keyword rules.
    Rules are declarative and defined outside this class — adding new rules
    requires only extending _REQUIRED_CLAUSES or _BANNED_KEYWORDS above.
    """

    def __init__(
        self,
        required_clauses: list[RequiredClause] = _REQUIRED_CLAUSES,
        banned_keywords: list[BannedKeyword] = _BANNED_KEYWORDS,
    ) -> None:
        # Accept custom rule sets to support per-tenant rule overrides in the future.
        self._required_clauses = required_clauses
        self._banned_keywords = banned_keywords

    def check_required_clauses(self, text: str) -> list[str]:
        """
        Checks whether each required clause is present in the document text.
        Matching is case-insensitive. A clause passes if any of its patterns
        produce a match anywhere in the text.
        Returns a list of violation strings for missing clauses.
        """
        violations: list[str] = []
        lower_text = text.lower()

        for clause in self._required_clauses:
            found = any(
                re.search(pattern, lower_text) for pattern in clause.patterns
            )
            if not found:
                violations.append(
                    f"Missing required clause: '{clause.name}' — {clause.description}"
                )

        return violations

    def check_banned_keywords(self, text: str) -> list[str]:
        """
        Scans for banned keywords using word-boundary anchored patterns.
        Case-insensitive. Returns a violation string for each distinct keyword found.
        Using word boundaries avoids false positives on partial string matches.
        """
        violations: list[str] = []
        lower_text = text.lower()

        for banned in self._banned_keywords:
            if re.search(banned.pattern, lower_text):
                violations.append(
                    f"Banned keyword detected: '{banned.keyword}' — {banned.description}"
                )

        return violations

    def run_checks(self, text: str) -> ComplianceResult:
        """
        Runs all compliance checks and aggregates results.
        Returns a ComplianceResult dict with a boolean `compliant` flag
        and a flat list of all violation messages. An empty `violations`
        list means the document is fully compliant.
        """
        violations: list[str] = []
        violations.extend(self.check_required_clauses(text))
        violations.extend(self.check_banned_keywords(text))

        return ComplianceResult(
            compliant=len(violations) == 0,
            violations=violations,
        )
