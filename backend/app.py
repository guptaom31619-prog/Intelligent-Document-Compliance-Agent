import os
import shutil

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from agent.graph import compliance_graph
from agent.state import DocumentState

# ---------------------------------------------------------------------------
# Application setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Intelligent Document Compliance Agent",
    description="Processes documents through a LangGraph pipeline for PII redaction, "
                "prompt injection detection, and compliance rule evaluation.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".png", ".jpg", ".jpeg"}


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.post("/analyze-document")
async def analyze_document(file: UploadFile) -> JSONResponse:
    """
    Document compliance analysis endpoint.

    Workflow:
      1. Validate the uploaded file's extension against the supported formats.
      2. Persist the file to the uploads/ directory so the pipeline can read it.
      3. Construct a DocumentState with the saved file path.
      4. Invoke the compiled LangGraph pipeline (parse → guardrail → redact → comply).
      5. Return the guardrail and compliance results as JSON.
      6. Clean up the temporary file regardless of pipeline outcome.
    """
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{ext}'. "
                   f"Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    file_location = os.path.join(UPLOAD_DIR, file.filename)

    try:
        # Persist upload to disk — Unstructured requires a real file path.
        with open(file_location, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Build initial state and run the full agent pipeline.
        state = DocumentState(file_path=file_location)
        result = compliance_graph.invoke(state)

        guardrail = result.get("guardrail_result")
        compliance = result.get("compliance_result")
        pii = result.get("pii_result")

        # When the guardrail halts the pipeline, downstream nodes never run.
        if not compliance and guardrail and not guardrail.get("safe", True):
            compliance = {
                "compliant": False,
                "violations": ["Pipeline halted — prompt injection detected."],
            }

        if not pii:
            pii = {"pii_found": False, "total_count": 0, "findings": []}

        return JSONResponse(content={
            "filename": file.filename,
            "guardrail_result": guardrail,
            "pii_result": pii,
            "compliance_result": compliance,
        })

    except ValueError as exc:
        # Raised by the parser for unsupported types that bypass extension check.
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Pipeline error: {str(exc)}",
        ) from exc

    finally:
        # Always remove the temporary file to avoid unbounded disk growth.
        if os.path.exists(file_location):
            os.remove(file_location)


@app.get("/health")
async def health_check() -> dict:
    """Liveness probe — confirms the API is running."""
    return {"status": "ok"}
