from langgraph.graph import END, StateGraph

from agent.nodes import (
    compliance_check_node,
    guardrail_node,
    parse_document_node,
    pii_redaction_node,
)
from agent.state import DocumentState


def _should_continue_after_guardrail(state: DocumentState) -> str:
    """
    Conditional edge evaluated after the guardrail node.
    If an injection attempt was detected, the pipeline routes to END
    immediately — skipping compliance checks to avoid processing adversarial
    content. The caller can inspect state.guardrail_result for the reason.
    """
    result = state.guardrail_result or {}
    return "compliance_check" if result.get("safe", True) else END


def build_graph() -> StateGraph:
    """
    Constructs and compiles the LangGraph compliance agent pipeline.

    Execution order:
        parse_document → guardrails → pii_redaction → compliance_check → END

    The guardrail node runs immediately after parsing so that adversarial
    document content is caught before any redaction or compliance logic
    (and before any future LLM calls are introduced). If the guardrail
    fires, the pipeline halts via a conditional edge and the compliance
    check is skipped entirely.

    Returns a compiled LangGraph app ready to be invoked with a DocumentState.
    """
    graph = StateGraph(DocumentState)

    # Register nodes — each maps a string key to a node function in nodes.py.
    graph.add_node("parse_document", parse_document_node)
    graph.add_node("guardrails", guardrail_node)
    graph.add_node("pii_redaction", pii_redaction_node)
    graph.add_node("compliance_check", compliance_check_node)

    # Entry point — the pipeline always starts with document ingestion.
    graph.set_entry_point("parse_document")

    # parse_document → guardrails (unconditional)
    # Run injection detection on raw text before any further processing.
    graph.add_edge("parse_document", "guardrails")

    # guardrails → pii_redaction OR END (conditional)
    # Halts the pipeline if an injection attempt is detected.
    graph.add_conditional_edges(
        "guardrails",
        _should_continue_after_guardrail,
        {
            "compliance_check": "pii_redaction",
            END: END,
        },
    )

    # pii_redaction → compliance_check (unconditional)
    # Compliance rules always run on the redacted copy of the text.
    graph.add_edge("pii_redaction", "compliance_check")

    # compliance_check → END (unconditional)
    graph.add_edge("compliance_check", END)

    return graph.compile()


# Module-level compiled graph — import and invoke this directly from app.py
# or any service layer. Compiling once at import time avoids rebuild overhead
# on every request.
compliance_graph = build_graph()
