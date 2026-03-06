from pydantic import BaseModel, Field


class DocumentState(BaseModel):
    """
    Shared state object passed between every node in the LangGraph pipeline.

    LangGraph nodes receive this state, perform their work, and return a
    partial update. The graph merges updates back into the state before
    passing it to the next node. All fields are optional except `file_path`
    so that nodes can be invoked independently during testing without
    requiring the full pipeline to have run first.

    Field lifecycle:
      file_path        → set at pipeline entry (document upload / trigger)
      text             → populated by the document parsing node
      redacted_text    → populated by the PII redaction node
      guardrail_result → populated by the prompt injection guard node
      compliance_result → populated by the compliance rules engine node
    """

    file_path: str = Field(
        ...,
        description="Absolute or relative path to the source document being processed.",
    )

    text: str | None = Field(
        default=None,
        description="Raw extracted text produced by the document parser.",
    )

    redacted_text: str | None = Field(
        default=None,
        description="PII-redacted version of the extracted text, safe for LLM consumption.",
    )

    compliance_result: dict | None = Field(
        default=None,
        description=(
            "Output of the compliance rules engine. "
            "Schema: {'compliant': bool, 'violations': list[str]}"
        ),
    )

    pii_result: dict | None = Field(
        default=None,
        description=(
            "Output of the PII detection scan. "
            "Schema: {'pii_found': bool, 'total_count': int, 'findings': list}"
        ),
    )

    guardrail_result: dict | None = Field(
        default=None,
        description=(
            "Output of the prompt injection guard. "
            "Schema: {'safe': bool, 'reason': str}"
        ),
    )
