# Intelligent Document Compliance Agent

An AI-powered document compliance pipeline that ingests documents (PDF, DOCX, images), runs them through a multi-step agent for PII redaction, prompt injection detection, and regulatory compliance checking.

## Architecture

```
                    ┌────────────┐
   Upload ──────────► Parse Doc  │
                    └─────┬──────┘
                          │
                    ┌─────▼──────┐    ┌──────────┐
                    │ Guardrails ├───►│   END     │  (if injection detected)
                    └─────┬──────┘    └──────────┘
                          │ safe
                    ┌─────▼──────┐
                    │PII Detect  │
                    │ & Redact   │
                    └─────┬──────┘
                          │
                    ┌─────▼──────┐
                    │ Compliance │
                    │   Check    │
                    └─────┬──────┘
                          │
                       Response
```

The pipeline is built as a **LangGraph state machine** with conditional edges — the guardrail node halts the entire pipeline if prompt injection is detected, preventing adversarial content from reaching downstream nodes or any LLM call.

## Tech Stack

| Layer    | Technology                          |
|----------|-------------------------------------|
| Backend  | Python, FastAPI, LangGraph          |
| Frontend | React, TypeScript, Vite             |
| Parsing  | pypdf, python-docx, pytesseract     |
| LLM      | OpenAI API (planned integration)    |
| CI/CD    | GitHub Actions                      |

## Project Structure

```
├── .github/workflows/ci.yml           # CI — runs tests on every push
├── .gitignore
├── Makefile                            # Dev commands (install, dev, test, clean)
├── README.md
│
├── backend/
│   ├── .env.example                    # Required env vars (never committed)
│   ├── requirements.txt                # Production dependencies
│   ├── requirements-dev.txt            # Adds pytest + reportlab for testing
│   ├── app.py                          # FastAPI entry point + CORS
│   ├── agent/
│   │   ├── graph.py                    # LangGraph pipeline (nodes + edges)
│   │   ├── nodes.py                    # Pipeline step functions
│   │   └── state.py                    # DocumentState shared across nodes
│   ├── compliance/
│   │   ├── pii_redactor.py             # PII detection & redaction (regex)
│   │   └── rules_engine.py             # Clause & keyword compliance rules
│   ├── document_processing/
│   │   └── parser.py                   # PDF / DOCX / image text extraction
│   ├── guardrails/
│   │   └── prompt_injection.py         # Prompt injection detection & sanitization
│   └── tests/                          # 54 pytest tests
│       ├── conftest.py                 # Auto-generates test fixtures
│       ├── test_guardrails.py
│       ├── test_parser.py
│       ├── test_pii_redactor.py
│       ├── test_pipeline.py
│       └── test_rules_engine.py
│
└── frontend/
    ├── package.json
    ├── tsconfig.json
    ├── vite.config.ts
    └── src/
        ├── App.tsx
        ├── main.tsx
        ├── index.css
        └── components/
            ├── DocumentAnalyzer.tsx     # Upload + results UI
            └── DocumentAnalyzer.module.css
```

## Getting Started

### Prerequisites

- Python 3.13+
- Node.js 20+
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) (for image parsing)

```bash
# macOS
brew install tesseract

# Ubuntu / Debian
sudo apt install tesseract-ocr
```

### Install & Run

```bash
make install   # Install all dependencies (backend + frontend)
make dev        # Start both servers (backend :8000, frontend :5173)
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

### Environment Variables

```bash
cp backend/.env.example backend/.env
# Edit backend/.env with your real values
```

Required variables (see `.env.example`):

| Variable         | Description          |
|------------------|----------------------|
| `OPENAI_API_KEY` | OpenAI API key       |

## API

### `POST /analyze-document`

Upload a document for compliance analysis.

```bash
curl -X POST http://localhost:8000/analyze-document \
  -F "file=@contract.pdf"
```

**Response:**

```json
{
  "filename": "contract.pdf",
  "guardrail_result": {
    "safe": true,
    "reason": "No injection patterns detected."
  },
  "pii_result": {
    "pii_found": true,
    "total_count": 3,
    "findings": [
      { "type": "emails", "count": 1, "examples": ["jan***"] },
      { "type": "phone_numbers", "count": 1, "examples": ["555***"] },
      { "type": "ssn", "count": 1, "examples": ["123***"] }
    ]
  },
  "compliance_result": {
    "compliant": false,
    "violations": [
      "Missing required clause: 'Termination'"
    ]
  }
}
```

### `GET /health`

Liveness probe.

## Pipeline Modules

### Document Parser
Extracts text from PDF (pypdf), DOCX (python-docx), and images (pytesseract OCR). Auto-detects format by file extension.

### Prompt Injection Guard
Regex-based detection of 15+ adversarial patterns (jailbreak, role override, instruction hijacking). Two modes: fail-fast (`detect_prompt_injection`) or strip-and-continue (`sanitize_prompt`).

### PII Redactor
Detects and replaces emails, phone numbers, credit card numbers, and SSNs with `[REDACTED_*]` tokens. Reports what was found (type, count, masked preview) before redacting.

### Compliance Rules Engine
Checks for required legal clauses (Governing Law, Confidentiality, Termination, Dispute Resolution, Limitation of Liability) and banned keywords (password, api_key, access_token, secret). Declarative rule definitions — add new rules without touching engine logic.

## Testing

```bash
make test            # Run backend tests + frontend type check & build
make test-backend    # Backend only (54 pytest tests)
make test-frontend   # Frontend only (tsc + vite build)
```

Test fixtures are auto-generated by `conftest.py` — no manual setup needed.

## CI/CD

GitHub Actions runs automatically on every push:

| Job              | Steps                                          |
|------------------|------------------------------------------------|
| Backend Tests    | Python 3.13 + tesseract → `pip install` → `pytest` |
| Frontend Build   | Node 20 → `npm ci` → `tsc --noEmit` → `vite build` |

## Make Commands

| Command              | Description                                    |
|----------------------|------------------------------------------------|
| `make install`       | Install backend + frontend dependencies        |
| `make dev`           | Start both servers concurrently                |
| `make test`          | Run all tests (backend + frontend)             |
| `make test-backend`  | Run pytest suite only                          |
| `make test-frontend` | Type check + build frontend only               |
| `make stop`          | Kill processes on :8000 and :5173              |
| `make clean`         | Remove venv, node_modules, caches              |
| `make help`          | Show all available commands                    |

## Security

- All `.env` files are gitignored — only `.env.example` is committed
- PII is redacted before any LLM processing
- Prompt injection guard runs before any downstream pipeline node
- No hardcoded secrets, API keys, or credentials in source code
- `.gitignore` blocks `.env`, `*.pem`, `*.key`, `*.cert`, `credentials.json`, `service-account*.json`

## License

MIT
