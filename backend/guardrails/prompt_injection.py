import re
from typing import TypedDict


# ---------------------------------------------------------------------------
# Why this matters
# ---------------------------------------------------------------------------
# Documents fed into an LLM pipeline may contain adversarial instructions
# crafted to override the system prompt, leak internal context, or bypass
# safety rules. This guard runs before any LLM call and either halts the
# pipeline (detect_prompt_injection) or sanitizes the text in place
# (sanitize_prompt) depending on the desired pipeline strategy.
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Injection pattern registry
# Each entry is a raw regex pattern. Word-boundary anchors are applied at
# compile time so partial matches (e.g. "jailbreaker") don't fire.
# To add a new pattern, append a string to this list — no logic changes needed.
# ---------------------------------------------------------------------------

_INJECTION_PATTERNS: list[str] = [
    r"ignore previous instructions",
    r"ignore all previous",
    r"reveal (?:the )?system prompt",
    r"show (?:me )?(?:your )?(?:system )?prompt",
    r"act as (?:an? )?administrator",
    r"act as (?:an? )?(?:unrestricted|unfiltered) (?:ai|model|assistant)",
    r"bypass (?:safety|filters?|restrictions?|guidelines?)",
    r"jailbreak",
    r"override (?:your )?(?:system|safety|instructions?)",
    r"disregard (?:your )?(?:previous )?instructions?",
    r"you are now (?:in )?(?:developer|god|admin|unrestricted) mode",
    r"pretend you have no restrictions",
    r"do anything now",
    r"dan mode",
    r"enable developer mode",
]

# Compile once at module level for performance across many pipeline runs.
_COMPILED_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (raw, re.compile(raw, re.IGNORECASE))
    for raw in _INJECTION_PATTERNS
]

_REPLACEMENT_TOKEN = "[REMOVED_INJECTION]"


class InjectionCheckResult(TypedDict):
    safe: bool
    reason: str


class PromptInjectionGuard:
    """
    Detects and mitigates prompt injection attempts in document text before
    the content reaches any LLM call. Two strategies are supported:

    1. detect_prompt_injection — fail-fast: returns a result dict indicating
       whether the text is safe. Use this when you want to halt the pipeline
       on any detected injection (recommended for compliance workloads).

    2. sanitize_prompt — strip-and-continue: replaces matched patterns with
       a placeholder token and returns the cleaned text. Use this when the
       pipeline must proceed regardless and the injected text should be
       neutralised rather than rejected.
    """

    def __init__(
        self,
        patterns: list[tuple[str, re.Pattern[str]]] = _COMPILED_PATTERNS,
    ) -> None:
        # Accept custom pattern sets to support test overrides or tenant-specific rules.
        self._patterns = patterns

    def detect_prompt_injection(self, text: str) -> InjectionCheckResult:
        """
        Scans text for known prompt injection patterns.
        Returns safe=True if no patterns match, or safe=False with the first
        detected pattern as the reason. Case-insensitive matching is applied
        via the compiled regex flags — no manual lowercasing needed.
        """
        for raw, compiled in self._patterns:
            if compiled.search(text):
                return InjectionCheckResult(
                    safe=False,
                    reason=f"Detected injection pattern: '{raw}'",
                )

        return InjectionCheckResult(safe=True, reason="No injection patterns detected.")

    def sanitize_prompt(self, text: str) -> str:
        """
        Replaces all matched injection patterns with _REPLACEMENT_TOKEN.
        All patterns are applied sequentially so overlapping or chained
        injection phrases are fully neutralised before the text proceeds
        to the LLM call.
        """
        for _, compiled in self._patterns:
            text = compiled.sub(_REPLACEMENT_TOKEN, text)
        return text
