ibqy wlph xbtr txoj


# 🚗 Agent — SAV Stellantis 

------------------------------------------------
cd LLM-Agent-SAV\frontend ;

npm run dev   
------------------------------------------------
cd LLM-Agent-SAV\backend  ;

.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
------------------------------------------------
# 1. Stage all changes
git add -A ;

# 2. Commit with a message describing what you changed
git commit -m "message here" ;

# 3. Push to GitHub
git push ;


An AI-powered **Service Après-Vente (After-Sales Support)** automation system built with FastAPI + Gemini AI. It ingests customer support tickets, retrieves relevant historical cases from a vector knowledge base, and generates empathetic, multilingual responses tailored to each customer's issue — all with a React frontend split into a **Customer Portal** and an **Admin Panel**.

## ✨ Features

- **Automatic Context Extraction** — LLM extracts urgency, vehicle entities (VIN, model, mileage) and issue summary from raw customer messages
- **RAG-Powered Matching** — Semantic similarity search against a Chroma vector store returns the most relevant historical cases
- **Safeguard Business Logic** — Rules determine whether to send a complete response, request more information, or escalate
- **AI-Generated Replies** — Gemini drafts a professional, empathetic reply in the customer's own language
- **Knowledge Base Ingestion** — Upload PDF/DOCX/TXT documents; they are chunked, embedded, and indexed automatically
- **Multilingual** — Auto-detects language; supports FR, EN, ES, DE, IT, AR
- **Dual-Role Frontend** — Customer Portal (submit tickets) + Admin Panel (read emails, generate AI responses)

---

## 🏗️ Architecture

### Service Pipeline

```
┌──────────────────────────────────────────────────────────────────────────┐
│                        POST /api/v1/process                              │
│                       (Customer Ticket Input)                            │
└────────────────────────────────┬─────────────────────────────────────────┘
                                 │
           ┌─────────────────────▼────────────────────┐
           │         1. Context Extraction             │
           │         (Gemini LLM — Smart Parse)        │
           │  issue_summary · urgency · key_entities   │
           └─────────────────────┬────────────────────┘
                                 │
           ┌─────────────────────▼────────────────────┐
           │         2. Agent RAG Retrieval          │
           │         (ChromaDB Vector Search)          │
           │  top_k matches · confidence_score         │
           └─────────────────────┬────────────────────┘
                                 │
           ┌─────────────────────▼────────────────────┐
           │         3. Safeguard Decision             │
           │         (Business Rules — No LLM)        │
           │  strong_match / weak_match / no_match     │
           │  → complete_response / follow_up / escalate│
           └─────────────────────┬────────────────────┘
                                 │
           ┌─────────────────────▼────────────────────┐
           │         4. Response Generation            │
           │         (Gemini LLM — Draft Reply)        │
           │  tone-matched · language-aware · evidence │
           └─────────────────────┬────────────────────┘
                                 │
           ┌─────────────────────▼────────────────────┐
           │         5. Trace Storage                  │
           │         (MinIO Object Store)              │
           │  JSON trace saved per interaction         │
           └──────────────────────────────────────────┘
```

### Service Map

| Service | LLM Required | File | Purpose |
|---------|:------------:|------|---------|
| **LLM Provider** | ✅ | `llm/provider.py` | Gemini API wrapper (generate_draft) |
| **Language Detector** | ❌ | `lang/detector.py` | Detects message language |
| **Agent 5 Retrieval** | ❌ | `rag/agent5_retrieval.py` | Vector similarity search + match classification |
| **Safeguards** | ❌ | `business_rules/safeguards.py` | Determines response mode from match result |
| **Response Generator** | ✅ | `response/generator.py` | Builds prompt and calls Gemini |
| **Ingestion Pipeline** | ❌ | `ingestion/pipeline.py` | Chunks and indexes uploaded documents |
| **Vector Store** | ❌ | `vectorstore/chroma_store.py` | ChromaDB interface |
| **MinIO Client** | ❌ | `storage/minio_client.py` | Saves interaction traces as JSON |

### Project Structure

```
agent-llm-SAV/├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app entry point
│   │   ├── core/
│   │   │   └── config.py              # Settings via pydantic-settings
│   │   ├── api/
│   │   │   ├── router.py              # API router
│   │   │   └── endpoints.py           # /health /ingest /search /process
│   │   ├── schemas/
│   │   │   └── domain.py              # Pydantic request/response schemas
│   │   └── services/
│   │       ├── llm/provider.py        # Gemini LLM client
│   │       ├── lang/detector.py       # Language detection
│   │       ├── rag/agent_retrieval.py# RAG matching logic
│   │       ├── business_rules/        # Safeguard decision engine
│   │       ├── response/generator.py  # Response prompt + generation
│   │       ├── ingestion/pipeline.py  # Document ingestion
│   │       ├── vectorstore/           # ChromaDB integration
│   │       ├── embeddings/            # Gemini embedding provider
│   │       └── storage/minio_client.py
│   ├── data/
│   │   └── vectorstore/               # Persisted ChromaDB index
│   ├── .env                           # Environment config
│   └── requirements.txt
│
└── frontend/                          # React (Vite) application
    ├── index.html
    ├── vite.config.js                 # Dev proxy → :8000
    └── src/
        ├── App.jsx                    # Root with User/Admin role switcher
        ├── App.css                    # Global styles + header + ticker
        ├── api/client.js              # Axios: processTicket / ingestFile / checkHealth
        ├── store/tickets.js           # localStorage ticket store
        └── components/
            ├── UserPage.jsx/.css      # Customer support form
            ├── AdminPage.jsx/.css     # Email inbox + AI response generation
            ├── TicketForm.jsx/.css    # Shared form (user/direct modes)
            ├── ResultPanel.jsx/.css   # AI response + extracted context display
            ├── KPICards.jsx/.css      # Language / confidence / urgency / mode
            └── StatusBadge.jsx/.css   # Urgency / match / mode pill badges
```

---

## 🖥️ React Frontend

A **Vite + React** web application providing two distinct experiences: a customer-facing support portal and an admin email management panel.

### Key Features

| Feature | Description |
|---------|-------------|
| **Customer Portal** | Submit support tickets with VIN, model, mileage and category |
| **Quick Examples** | Pre-filled English example messages (Peugeot 208, Jeep, Fiat 500) |
| **Admin Inbox** | Two-pane email reader — list on left, full message + metadata on right |
| **AI Response** | One-click "Generate AI Response" per ticket; shows KPI cards + draft |
| **Knowledge Base** | Drag-and-drop document upload for RAG ingestion |
| **Health Indicator** | Live API status dot in header (polls every 30s) |
| **Multilingual** | Language override dropdown: FR, EN, ES, DE, IT, AR |
| **Brand Ticker** | Animated scrolling bar of all 14 Stellantis brands |

### UI Flow

```mermaid
flowchart TD
    A[Customer fills form] --> B[Submit Request]
    B --> C[Stored in localStorage]
    C --> D[Admin sees ticket in inbox]
    D --> E[Click ticket to read email]
    E --> F[Click Generate AI Response]
    F --> G[POST /api/v1/process]
    G --> H{Response}
    H -->|complete_response| I[Show AI draft + KPI cards]
    H -->|follow_up_request| J[Show follow-up draft asking for more info]
    H -->|escalation| K[Show escalation notice]
```

### Response Modes

| Mode | Trigger | Behaviour |
|------|---------|-----------|
| `complete_response` | Strong match (≥ 0.72) | Full answer based on retrieved cases |
| `follow_up_request` | Weak match (0.45–0.72) | Politely asks for VIN / mileage / model |
| `escalation` | No match (< 0.30) | Routes to human advanced support |

---

## 🌐 API Endpoints

All endpoints are prefixed with `/api/v1`:

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/health` | Health check — confirms API + Gemini are online |
| `POST` | `/api/v1/ingest` | Upload a document file to the knowledge base |
| `POST` | `/api/v1/search` | Raw vector DB similarity search (testing) |
| `POST` | `/api/v1/process` | **Main endpoint** — full pipeline: extract → retrieve → safeguard → generate |

> [!IMPORTANT]  
> `/process` is the only endpoint needed for production use. It runs all 5 pipeline stages in a single synchronous call and saves a trace to MinIO.

---

## 📥 Process Endpoint

### Request Schema

```json
{
  "customer_message": "My 2022 Peugeot 208 won't start. VIN: VF3CCHNZ1HE123456, 35,000 km.",
  "vin": "VF3CCHNZ1HE123456",
  "model": "Peugeot 208",
  "mileage": 35000,
  "language_override": "en",
  "category": "breakdown"
}
```

| Field | Required | Description |
|-------|----------|-------------|
| `customer_message` | ✅ (min 10 chars) | Raw customer email or message text |
| `vin` | ❌ | 17-char Vehicle Identification Number |
| `model` | ❌ | Vehicle model name |
| `mileage` | ❌ | Vehicle mileage in km |
| `language_override` | ❌ | Force response language (`fr`, `en`, `es`, `de`, `it`, `ar`) |
| `category` | ❌ | Ticket category hint |

### Response Schema

```json
{
  "detected_language": "en",
  "normalized_context": {
    "detected_language": "en",
    "issue_summary": "2022 Peugeot 208 won't start, no dashboard errors",
    "urgency": "high",
    "key_entities": {
      "vin": "VF3CCHNZ1HE123456",
      "model": "Peugeot 208",
      "mileage": 35000
    }
  },
  "match_result": {
    "match_status": "strong_match",
    "confidence_score": 0.87,
    "top_matches": [...],
    "reasoning": "Found 2 similar cases involving starting failures on Peugeot 208"
  },
  "response_draft": {
    "response_text": "Dear Customer,\n\nThank you for contacting Stellantis...",
    "mode": "complete_response",
    "evidence_summary": "Used 2 retrieved cases to inform the response."
  },
  "status_path_taken": "complete_response"
}
```

---

## 🔄 Matching Thresholds

| Score | Status | Response Mode |
|-------|--------|---------------|
| ≥ 0.72 | `strong_match` | `complete_response` |
| 0.45 – 0.72 | `weak_match` | `follow_up_request` |
| 0.30 – 0.45 | `no_match` | `escalation` |
| < 0.30 | `no_match` | `escalation` |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- Google Gemini API key
- MinIO running locally (optional — traces are skipped if unavailable)

### Installation

1. **Clone and enter the project**
   ```bash
   cd agent-5-oussama
   ```

2. **Backend — create virtual environment**
   ```bash
   cd backend
   python -m venv venv
   .\venv\Scripts\activate   # Windows
   pip install -r requirements.txt
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Set GEMINI_API_KEY in .env
   ```

4. **Frontend — install dependencies**
   ```bash
   cd ../frontend
   npm install
   ```

### Running the Application

Open **3 separate terminals**:

**Terminal 1 — Backend API (port 8000)**
```powershell
cd agent-5-oussama\backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**Terminal 2 — React Frontend (port 5173)**
```powershell
cd agent-5-oussama\frontend
npm run dev
```

**Terminal 3 — (Optional) Streamlit legacy UI (port 8502)**
```powershell
cd agent-5-oussama\backend
.\venv\Scripts\python.exe -m streamlit run frontend/app.py --server.port 8502
```

**Access the application:**
- 🖥️ **React Frontend**: http://localhost:5173
- 🔌 **Backend API**: http://localhost:8000
- 📚 **API Docs (Swagger)**: http://localhost:8000/docs

---

## ⚙️ Configuration

Configure via `.env` file in `backend/`:

| Variable | Description | Default |
|----------|-------------|---------|
| `GEMINI_API_KEY` | Google Gemini API key | *required* |
| `GEMINI_MODEL` | Gemini model for generation | `gemini-2.5-flash` |
| `GEMINI_EMBEDDING_MODEL` | Gemini embedding model | `models/gemini-embedding-001` |
| `VECTOR_DB_PATH` | Path to ChromaDB storage | `./data/vectorstore` |
| `APP_ENV` | Environment | `development` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `API_PREFIX` | API route prefix | `/api/v1` |
| `STRONG_MATCH_THRESHOLD` | Minimum score for complete response | `0.72` |
| `WEAK_MATCH_THRESHOLD` | Minimum score for follow-up | `0.45` |
| `TOP_K_RETRIEVAL` | Number of RAG results to retrieve | `3` |
| `MINIO_ENDPOINT` | MinIO endpoint | `127.0.0.1:9000` |
| `MINIO_BUCKET_NAME` | MinIO bucket for traces | `agent5-oussama` |

---

## 📝 Complete Example

### 1 — Process a Customer Ticket

```bash
curl -X POST "http://localhost:8000/api/v1/process" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_message": "My 2021 Jeep Grand Cherokee shows transmission error P0730. VIN 1C4RJFLG3MC500001, 52,000 miles, still under warranty. Vehicle is not driveable.",
    "vin": "1C4RJFLG3MC500001",
    "model": "Jeep Grand Cherokee",
    "mileage": 52000
  }'
```

**Response:**
```json
{
  "detected_language": "en",
  "normalized_context": {
    "issue_summary": "Transmission error code P0730 — vehicle immobilised, warranty active",
    "urgency": "high",
    "key_entities": {
      "vin": "1C4RJFLG3MC500001",
      "model": "Jeep Grand Cherokee",
      "mileage": 52000
    }
  },
  "match_result": {
    "match_status": "strong_match",
    "confidence_score": 0.91,
    "reasoning": "Found 3 cases matching P0730 on Grand Cherokee with warranty coverage"
  },
  "response_draft": {
    "response_text": "Dear Customer,\n\nThank you for contacting Jeep Support...",
    "mode": "complete_response",
    "evidence_summary": "Used 3 retrieved cases to inform the response."
  },
  "status_path_taken": "complete_response"
}
```

### 2 — Ingest a Document into the Knowledge Base

```bash
curl -X POST "http://localhost:8000/api/v1/ingest" \
  -F "file=@warranty_procedures.pdf"
```

**Response:**
```json
{
  "success": true,
  "chunks_indexed": 42,
  "source_id": "warranty_procedures.pdf"
}
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend Framework** | FastAPI 0.109 |
| **LLM** | Google Gemini (`gemini-2.5-flash`) |
| **Embeddings** | Google Gemini (`gemini-embedding-001`) |
| **Vector Database** | ChromaDB |
| **Trace Storage** | MinIO |
| **Language Detection** | langdetect |
| **Validation** | Pydantic v2 |
| **Server** | Uvicorn |
| **Frontend** | React 18 + Vite |
| **HTTP Client (FE)** | Axios |

---

## 🌍 Supported Domains

| Brand | Language |
|-------|---------|
| Peugeot, Citroën, DS, Opel, Vauxhall | French, English, German |
| Fiat, Alfa Romeo, Maserati, Abarth, Lancia | Italian, English |
| Jeep, Dodge, Ram, Chrysler | English |

> Auto-detection covers **FR · EN · ES · DE · IT · AR**

---

## 📄 License

MIT License
