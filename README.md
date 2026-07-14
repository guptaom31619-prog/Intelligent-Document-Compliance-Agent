# Intelligent Document Compliance Agent

[![CI](https://github.com/guptaom31619-prog/Intelligent-Document-Compliance-Agent/actions/workflows/ci.yml/badge.svg)](https://github.com/guptaom31619-prog/Intelligent-Document-Compliance-Agent/actions/workflows/ci.yml)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB.svg)](https://react.dev/)
[![LangGraph](https://img.shields.io/badge/LangGraph-agent-purple.svg)](https://langchain-ai.github.io/langgraph/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **Demo project** — upload a PDF, DOCX, or image and run it through a LangGraph compliance pipeline: prompt-injection guard → PII redaction → clause/keyword rules. Runs fully offline (no API key required).

---

## What this demo shows

- Multi-step **LangGraph** state machine with a fail-fast guardrail edge
- Document parsing for **PDF**, **DOCX**, and images (**Tesseract OCR**)
- Regex-based **prompt injection** detection (15+ adversarial patterns)
- **PII detection & redaction** (email, phone, SSN, credit card)
- Declarative **compliance rules** (required clauses + banned keywords)
- Full-stack UI: **FastAPI** + **React / TypeScript / Vite**
- GitHub Actions CI on every push (pytest · typecheck · lint · build)

---

## Architecture

```
                    ┌────────────┐
   Upload ──────────► Parse Doc  │
                    └─────┬──────┘
                          │
                    ┌─────▼──────┐    ┌──────────┐
                    │ Guardrails ├───►│   END     │  (injection → halt)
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

The guardrail node short-circuits the graph when injection is detected, so adversarial content never reaches downstream nodes.

---

## Tech stack

| Layer | Tech |
|-------|------|
| Backend | Python 3.13 · FastAPI · LangGraph · Pydantic |
| Parsing | pypdf · python-docx · pytesseract |
| Frontend | React 19 · TypeScript · Vite |
| CI | GitHub Actions |

---

## Project structure

```
Intelligent-Document-Compliance-Agent/
├── .github/workflows/ci.yml     # CI — tests + frontend build on every push
├── Makefile                     # install · dev · test · clean
├── LICENSE
├── README.md
│
├── backend/
│   ├── app.py                   # FastAPI entrypoint
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── .env.example
│   ├── agent/                   # LangGraph graph, nodes, state
│   ├── compliance/              # PII redactor + rules engine
│   ├── document_processing/     # PDF / DOCX / image parser
│   ├── guardrails/              # Prompt injection detection
│   └── tests/                   # Pytest suite (~54 tests)
│
└── frontend/
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── App.tsx
        └── components/
            └── DocumentAnalyzer.tsx
```

---

## Quick start

### Prerequisites

- Python **3.13+**
- Node.js **20+**
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) (image parsing)

```bash
# macOS
brew install tesseract

# Ubuntu / Debian
sudo apt install tesseract-ocr
```

### Install & run

```bash
git clone https://github.com/guptaom31619-prog/Intelligent-Document-Compliance-Agent.git
cd Intelligent-Document-Compliance-Agent

make install
make dev
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| Swagger docs | http://localhost:8000/docs |

No API key is required for the current demo. Copy `backend/.env.example` → `backend/.env` only if you add an LLM node later.

---

## API

### `POST /analyze-document`

```bash
curl -X POST http://localhost:8000/analyze-document \
  -F "file=@contract.pdf"
```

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
    "violations": ["Missing required clause: 'Termination'"]
  }
}
```

### `GET /health`

Liveness probe.

---

## Pipeline modules

| Module | Role |
|--------|------|
| **Document parser** | Extracts text from PDF, DOCX, and images (OCR) |
| **Prompt injection guard** | Fail-fast or sanitize adversarial patterns |
| **PII redactor** | Detects & replaces emails, phones, cards, SSNs |
| **Rules engine** | Required clauses + banned keywords (declarative) |

---

## Testing

```bash
make test            # Backend pytest + frontend typecheck & build
make test-backend    # Pytest only
make test-frontend   # tsc + vite build
```

Fixtures are auto-generated by `conftest.py` — no manual setup.

---

## CI

On every push and pull request, GitHub Actions runs:

| Job | Checks |
|-----|--------|
| **Backend Tests** | Python 3.13 + Tesseract → `pytest` |
| **Frontend Build** | Node 20 → `tsc` · ESLint · Vite build |

Workflow: [`.github/workflows/ci.yml`](.github/workflows/ci.yml)

---

## Make commands

| Command | Description |
|---------|-------------|
| `make install` | Install backend + frontend deps |
| `make dev` | Start both servers |
| `make test` | Run all checks |
| `make stop` | Kill ports 8000 / 5173 |
| `make clean` | Remove venv, node_modules, caches |
| `make help` | List commands |

---

## License

MIT — see [LICENSE](LICENSE).
