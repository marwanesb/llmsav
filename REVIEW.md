# Project Review — LLM-Agent-SAV

> Generated: 2026-04-03 | Reviewer: Claude Sonnet 4.6

---

## 1. Project Overview

**LLM-Agent-SAV** is an AI-powered autonomous customer support system for automotive after-sales service (SAV), built for Stellantis. Its core purpose is to process incoming customer complaints and service requests — received via email — through a multi-agent pipeline that extracts structured information, matches against a knowledge base, and generates automated draft responses.

**Key goals:**
- Automate first-level triage of customer after-sales emails
- Extract VIN, vehicle model, mileage, and complaint context from unstructured text
- Match complaints against historical repair procedures via semantic search (RAG)
- Generate AI-drafted response emails for human review or direct dispatch
- Provide an admin dashboard to monitor, approve, and manage tickets
- Support multilingual input (French, English, Arabic, Spanish, German, Italian)

**Intended users:** Stellantis after-sales agents and their supervisors via a React web dashboard.

---

## 2. Architecture

### Folder Structure

```
LLM-Agent-SAV/
├── SAV/
│   ├── backend/
│   │   ├── app/
│   │   │   ├── agents/          # 7 LLM agents + orchestrator
│   │   │   │   ├── orchestrator.py
│   │   │   │   ├── agent1_reception.py   # Email intake & language detection
│   │   │   │   ├── agent1_intake.py      # Duplicate intake path (see issues)
│   │   │   │   ├── agent2_vision.py      # OCR / image analysis
│   │   │   │   ├── agent3_context.py     # Context extraction (OpenRouter)
│   │   │   │   ├── agent4_validation.py  # Data validation
│   │   │   │   ├── agent5_matching.py    # Semantic search + RAG
│   │   │   │   ├── agent6_response.py    # Draft generation (Groq)
│   │   │   │   └── agent7_relance.py     # Follow-up / escalation
│   │   │   ├── api/
│   │   │   │   ├── router.py
│   │   │   │   └── endpoints.py          # 620-line monolithic endpoint file
│   │   │   ├── core/
│   │   │   │   ├── config.py
│   │   │   │   ├── database.py
│   │   │   │   └── models.py
│   │   │   ├── schemas/
│   │   │   │   ├── domain.py
│   │   │   │   └── ocr.py
│   │   │   ├── services/
│   │   │   │   ├── llm.py
│   │   │   │   ├── embeddings.py
│   │   │   │   ├── vectorstore.py
│   │   │   │   ├── rag.py
│   │   │   │   ├── ingestion.py
│   │   │   │   ├── storage.py
│   │   │   │   ├── business_rules.py
│   │   │   │   ├── email_listener.py
│   │   │   │   ├── gmail_polling.py
│   │   │   │   ├── ticket_store.py
│   │   │   │   └── response.py
│   │   │   └── main.py
│   │   ├── data/
│   │   │   └── vectorstore/     # ChromaDB persistence
│   │   ├── uploads/             # File upload directory
│   │   ├── requirements.txt
│   │   └── .env
│   └── frontend/
│       ├── src/
│       │   ├── components/      # 8 React components
│       │   ├── api/client.js
│       │   ├── store/tickets.js
│       │   ├── App.jsx
│       │   └── main.jsx
│       ├── package.json
│       └── vite.config.js
├── CONTRIBUTING.md
└── README.md
```

### Pipeline Flow

```
Email → Agent1 (Intake + Language) → Agent2 (OCR if images)
      → Agent3 (Context Extraction) → Agent4 (Validation)
      → Agent5 (RAG Semantic Match) → Agent6 (Draft Response)
      → Agent7 (Relance/Escalation if no reply)
      → Admin Dashboard (human review & approval)
```

### Main Components

| Component | Role |
|-----------|------|
| FastAPI backend | REST API, orchestration, database access |
| LangGraph orchestrator | Stateful multi-agent workflow |
| PostgreSQL | Persistent ticket storage |
| ChromaDB | Vector store for RAG knowledge base |
| Ollama | Local LLM inference (partially used) |
| OpenRouter (Gemini) | Agent 3 context extraction |
| Groq (Llama 3.3) | Agent 6 response generation |
| React 19 frontend | Admin + user dashboards |
| MinIO (optional) | Object storage for attachments |

---

## 3. Tech Stack

### Backend
| Technology | Version/Notes |
|------------|---------------|
| Python | 3.10+ |
| FastAPI | Main API framework |
| LangChain | Agent/LLM orchestration |
| LangGraph | Multi-agent stateful graphs |
| SQLAlchemy | ORM for PostgreSQL |
| Pydantic v2 | Schema validation |
| ChromaDB | Vector database |
| Ollama | Local LLM runtime |
| OpenRouter | Gemini API gateway (Agent 3) |
| Groq | Llama 3.3-70b API (Agent 6) |
| httpx | Async HTTP client |
| langdetect | Language detection |
| Tesseract/OpenCV | OCR (partially integrated) |
| MinIO | Object storage |
| Alembic | Database migrations |

### Frontend
| Technology | Version/Notes |
|------------|---------------|
| React | 19 |
| Vite | Build tool |
| Axios | HTTP client |
| Zustand | State management (tickets.js) |
| ESLint | Linting |

### DevOps / Config
| Technology | Notes |
|------------|-------|
| Docker / Makefile | Container orchestration |
| Git | Multi-branch team workflow (7 branches) |
| PostgreSQL | Production DB |

---

## 4. Code Quality

### Strengths

- **Clean agent separation** — Each agent has a clearly defined responsibility, making the pipeline easy to reason about.
- **Pydantic schemas** — Input/output types are well-defined for most agents.
- **Singleton service pattern** — LLM, embedding, and vector store providers use singletons correctly.
- **Semantic search quality** — Agent 5 has solid RAG logic with entity-boosted re-ranking.
- **Frontend/backend separation** — Clean React + FastAPI split with a dedicated API client.
- **SQLAlchemy ORM** — Proper use of models and sessions.
- **Some logging** — Python `logging` module is configured and used in most places.
- **Documented README** — Comprehensive project overview and setup instructions.

### Weaknesses

- **`endpoints.py` is a 620-line monolith** — All API logic is in one file with no sub-routers. Should be split by domain (tickets, agents, admin, ingestion).
- **Mixed French/English comments and variable names** — Variables like `num_dossier`, comments like `[ERREUR]`, and endpoints mixing both languages create maintenance confusion.
- **Debug `print()` calls left in production paths** — e.g., `print(f"DEBUG: Processing ticket...")` in `/process`.
- **No test coverage** — Test files exist (`test_api.py`, `test_gen.py`, `test_import.py`) but appear minimal or placeholder; no fixtures, no CI integration.
- **Type inconsistencies** — Fields like `mileage: str` should be `Optional[int]`; `vin: str` should be `Optional[str]` since extraction can fail.
- **Duplicate code** — `agent3_context.py` has its `__main__` block duplicated twice (lines 222–265 and 269–312).
- **Two intake agents** — `agent1_reception.py` and `agent1_intake.py` both exist with overlapping responsibilities; it's unclear which is authoritative.
- **Magic numbers** — `ENTITY_BOOST = 0.08`, `random.randint(1000, 9999)` for ticket IDs, threshold values scattered across files.
- **Random ticket IDs** — `num_dossier = f"STL-2024-{random.randint(1000, 9999)}"` will cause collisions.

### Naming Conventions

- Python files and functions: generally follow `snake_case` — consistent.
- React components: `PascalCase` — consistent.
- Environment variables: `UPPER_SNAKE_CASE` — consistent.
- API route naming: partially inconsistent (`/tickets/clear` vs `/tickets/{id}/restore`).

---

## 5. Potential Issues

### CRITICAL — Security

**1. Exposed credentials in source code**
`SAV/backend/app/api/endpoints.py:44-45`:
```python
EMAIL_ADDRESS = "<redacted>"
EMAIL_PASSWORD = "<redacted>"
```
Email credentials were hardcoded directly in source. Credentials have been rotated and the code now loads them from environment variables.

**2. Credentials in .env committed to repository**
The `.env` file contains:
- Gmail credentials (`GMAIL_APP_PASSWORD`)
- PostgreSQL password (`admin12`)
- MinIO secret key
- Gemini API key in `.env.example`

Even if `.env` is now gitignored, these values may be in git history.

### HIGH — Security

**3. CORS wildcard in production**
`main.py`:
```python
allow_origins=["*"], allow_credentials=True, allow_methods=["*"]
```
This allows any origin to call the API with credentials — a CSRF risk.

**4. No authentication on any endpoint**
Every route — including `DELETE /tickets/clear` (deletes all tickets) and `POST /tickets/approve` — is publicly accessible with no token or session required.

**5. SSL verification disabled**
`agent6_response.py:11`: `httpx.Client(verify=False)` — disables certificate validation, enabling MITM attacks.

**6. No file upload validation**
The `/ingest` endpoint accepts any file with no size limit, no MIME type check, and no extension whitelist. Susceptible to DoS via large files or malicious uploads.

**7. Path traversal risk in base64 image saving**
`endpoints.py:205-217` — the `filename` parameter passed to `save_base64_image()` is not sanitized. A crafted filename like `../../etc/passwd` could write outside the upload directory.

### MEDIUM — Functional Bugs

**8. Agent 1 never detects images in plain-text emails**
The image detection logic only runs inside `if msg.is_multipart()`. Plain-text emails with embedded images will always have `has_images=False`, skipping Agent 2 entirely.

**9. Agent 3 hard exits if API key missing**
```python
if not OPENAI_API_KEY:
    raise SystemExit("[ERREUR] Clé API OpenRouter manquante...")
```
This crashes the entire backend process if the key is absent. Should raise a `HTTPException` instead.

**10. Random ticket ID collisions**
`num_dossier = f"STL-2024-{random.randint(1000, 9999)}"` — with only 9000 possible values, collisions become likely under moderate load.

**11. ChromaDB persistence not guaranteed**
Depending on ChromaDB version, the vector store may not persist between restarts without an explicit `.persist()` call. Knowledge base could silently reset.

**12. Stale frontend API calls**
`client.js` calls `/settings/email` and `/webhook/email` — neither endpoint exists in the backend. These will 404 silently.

**13. No rate limiting**
Any endpoint, including the LLM-heavy `/process`, can be called unlimited times. A single client can exhaust Groq/OpenRouter API quotas or crash Ollama.

**14. Database model unused**
`SortiePrincipal` model is defined in `models.py` but never referenced. Causes schema confusion.

---

## 6. Missing Parts

| Feature | Status | Notes |
|---------|--------|-------|
| Authentication / Authorization | Missing | No JWT, no session, no role-based access |
| Agent 2 (Vision/OCR) full implementation | Partial | Exists but not called from main pipeline |
| Email listener integration | Partial | `email_listener.py` exists but isn't wired to the main app |
| Webhook / real email ingestion | Incomplete | `.env` references `listening_email` but flow not complete |
| Unit tests | Minimal | Test files exist but coverage appears near zero |
| CI/CD pipeline | Missing | No GitHub Actions, no Dockerfile for CI |
| Input validation (file uploads) | Missing | No size/type/extension checks |
| Rate limiting | Missing | No throttling on any endpoint |
| Audit logging | Missing | No record of who approved/modified which ticket |
| Knowledge base management UI | Missing | Can ingest via API but no frontend for it |
| Consistent LLM provider | Inconsistent | Ollama, OpenRouter, and Groq used across 7 agents |
| Agent health/status monitoring | Missing | No `/health` endpoint showing agent readiness |
| Environment variable startup validation | Missing | App starts without verifying critical vars are set |
| Alembic migration files | Not visible | `alembic` in requirements but no `alembic/` directory found |
| Production deployment config | Missing | Makefile has Docker targets but no production compose |

---

## 7. Suggestions

### Immediate (Security — do before any deployment)

1. **Rotate all exposed credentials** — Gmail App Password, PostgreSQL password, MinIO keys, and Gemini API key. These appear in git history and must be considered compromised.
2. **Remove hardcoded credentials from source** — Move all secrets to environment variables and never commit `.env`.
3. **Add authentication** — Implement JWT-based auth (FastAPI `OAuth2PasswordBearer` or a library like `fastapi-users`). Gate all mutation endpoints behind `Depends(get_current_user)`.
4. **Restrict CORS** — Set `allow_origins` to the specific frontend domain(s) only. Remove `allow_credentials=True` unless explicitly needed.
5. **Re-enable SSL verification** — Remove `verify=False` from `httpx.Client`. If self-signed certs are needed locally, pass the cert path instead.
6. **Validate file uploads** — Add size limit, MIME type check, and extension whitelist to `/ingest`. Sanitize filenames before writing to disk.

### Short-term (Architecture & Quality)

7. **Consolidate LLM providers** — Decide on one provider strategy. If offline/local is a goal, route everything through Ollama. If cloud APIs are acceptable, unify under a single provider interface so agents are swappable.
8. **Split `endpoints.py`** — Separate into `api/tickets.py`, `api/agents.py`, `api/admin.py`, `api/ingestion.py`. The current 620-line file is unmaintainable.
9. **Fix ticket ID generation** — Use a UUID (`import uuid; uuid.uuid4().hex[:8]`) or a database auto-increment sequence instead of `random.randint`.
10. **Clarify `agent1_reception.py` vs `agent1_intake.py`** — Remove whichever is the non-canonical version or merge them.
11. **Add startup config validation** — Validate required environment variables at app startup and fail fast with a clear error message rather than crashing mid-request.
12. **Remove debug prints** — Replace all `print(f"DEBUG: ...")` calls with `logger.debug(...)`.

### Medium-term (Completeness)

13. **Write tests** — At minimum: unit tests for agent extraction logic (Agent 1, 4), integration tests for the `/process` endpoint with a mocked LLM, and a smoke test for the RAG pipeline.
14. **Complete Agent 2 (OCR)** — Wire `agent2_vision.py` into the orchestrator for multipart emails. Test with real images of vehicle damage or repair documents.
15. **Add rate limiting** — Use `slowapi` or a reverse proxy (nginx) to limit calls to expensive LLM endpoints.
16. **Implement audit logging** — Record every ticket state transition (created, approved, rejected, escalated) with timestamp and actor.
17. **Standardize API response envelope** — All endpoints should return `{ "status": "ok"|"error", "data": ..., "message": "..." }` for consistent frontend handling.
18. **Fix the ChromaDB persistence call** — Explicitly call `.persist()` after ingestion or upgrade to a version where auto-persistence is confirmed.

### Long-term (Robustness)

19. **Add a `/health` endpoint** — Return status of each dependency (DB, Ollama, ChromaDB, external APIs) so ops can monitor readiness.
20. **Add retry logic for LLM calls** — Use exponential backoff for Groq/OpenRouter calls that may time out or rate-limit.
21. **Implement structured logging** — Replace ad-hoc log messages with structured JSON logs (using `structlog` or similar) to enable log aggregation.
22. **Document the agent graph** — Add a diagram showing LangGraph node transitions and which agents can short-circuit the pipeline.

---

## 8. Summary

LLM-Agent-SAV is an ambitious and well-conceived multi-agent system with a clear real-world purpose. The pipeline architecture is logically sound — separating intake, OCR, context extraction, validation, semantic matching, response generation, and follow-up into distinct agents is the right design. The RAG implementation in Agent 5 is particularly well-crafted. The React frontend provides a functional admin interface and the project documentation (README, CONTRIBUTING) reflects an organized team.

However, the project has **critical security vulnerabilities that must be addressed before any production deployment**: real credentials are hardcoded in source files and committed to the repository, there is no authentication on any API endpoint, and CORS is fully open. Beyond security, the codebase shows signs of parallel development without sufficient integration — three different LLM providers are used across seven agents, two intake agents coexist with unclear ownership, and a 620-line monolithic endpoint file has accumulated without refactoring. Test coverage appears near zero, making it difficult to validate behavior across agents safely.

The foundation is solid and the project is closer to production-ready than many prototypes at this stage — but it needs a focused hardening sprint covering credentials, auth, test coverage, and LLM provider consolidation before it should handle real customer data.
