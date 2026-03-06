from agent.state import DocumentState
from compliance.pii_redactor import PIIRedactor
from compliance.rules_engine import ComplianceRulesEngine
from document_processing.parser import DocumentParser
from guardrails.prompt_injection import PromptInjectionGuard

# ---------------------------------------------------------------------------
# Module-level singletons — instantiated once per process, shared across all
# graph invocations. This avoids re-initialising heavy objects (e.g. regex
# compilation, rule loading) on every pipeline run.
# ---------------------------------------------------------------------------
parser = DocumentParser()
redactor = PIIRedactor()
rules_engine = ComplianceRulesEngine()
guard = PromptInjectionGuard()


# ---------------------------------------------------------------------------
# Node functions
# Each function receives the current DocumentState, performs one focused unit
# of work, and returns a dict of fields to merge back into the state.
# Returning a dict (rather than the full state) is the LangGraph convention
# for partial state updates — only the specified fields are overwritten.
# ---------------------------------------------------------------------------


def parse_document_node(state: DocumentState) -> dict:
    """
    Pipeline step 1 — Document Ingestion.
    Reads the file at state.file_path, extracts its text content using the
    appropriate Unstructured partition strategy (PDF / DOCX / image), and
    writes the normalized plain-text result into state.text.
    This is always the first node; downstream nodes depend on state.text.
    """
    text = parser.parse_document(state.file_path)
    return {"text": text}


def guardrail_node(state: DocumentState) -> dict:
    """
    Pipeline step 2 — Prompt Injection Guard.
    Scans state.text for adversarial instructions before any LLM call or
    further processing. Running this immediately after parsing ensures that
    injected content in the raw document cannot influence later nodes.
    The result is stored in state.guardrail_result as:
        {'safe': bool, 'reason': str}
    Downstream conditional edges in graph.py can halt the pipeline when
    safe=False.
    """
    if not state.text:
        return {"guardrail_result": {"safe": True, "reason": "No text to evaluate."}}

    result = guard.detect_prompt_injection(state.text)
    return {"guardrail_result": dict(result)}


def pii_redaction_node(state: DocumentState) -> dict:
    """
    Pipeline step 3 — PII Redaction.
    First scans for PII and records findings, then redacts. All subsequent
    nodes — including LLM calls — operate exclusively on redacted_text, so
    sensitive data never enters the AI pipeline.
    """
    if not state.text:
        return {"redacted_text": "", "pii_result": {"pii_found": False, "total_count": 0, "findings": []}}

    pii_report = redactor.detect(state.text)
    redacted = redactor.redact(state.text)
    return {"redacted_text": redacted, "pii_result": pii_report}


def compliance_check_node(state: DocumentState) -> dict:
    """
    Pipeline step 4 — Compliance Rules Evaluation.
    Runs the rules engine against state.redacted_text (post-PII-redaction)
    to check for required clauses and banned keywords. Stores the result in
    state.compliance_result as:
        {'compliant': bool, 'violations': list[str]}
    This is the final node in the core pipeline; results are returned to the
    caller via the graph's output state.
    """
    text = state.redacted_text or ""
    result = rules_engine.run_checks(text)
    return {"compliance_result": dict(result)}
