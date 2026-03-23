<div align="center">

<br/>

# 🚗 Stellantis SAV Agent — LLM Multi-Agent Platform

**An AI-powered autonomous customer after-sales support system for Stellantis.**  
Reads customer emails, understands them, validates data, matches historical cases, and generates intelligent repair responses — in multiple languages.

<br/>

[![FastAPI](https://img.shields.io/badge/FastAPI-0.111+-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/LangChain-0.3+-121212?style=for-the-badge&logo=langchain)](https://langchain.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Orchestrator-764ABC?style=for-the-badge)](https://langchain-ai.github.io/langgraph/)
[![React](https://img.shields.io/badge/React-18+-61DAFB?style=for-the-badge&logo=react)](https://react.dev/)
[![Ollama](https://img.shields.io/badge/Ollama-Local_LLM-000?style=for-the-badge&logo=ollama)](https://ollama.com/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-VectorStore-FF6F61?style=for-the-badge)](https://www.trychroma.com/)

</div>

---

## 📋 Table of Contents

- [Overview](#-overview)
- [System Architecture](#-system-architecture)
- [AI Agent Pipeline](#-ai-agent-pipeline)
- [Agent Descriptions](#-agent-descriptions)
- [Backend Services](#-backend-services)
- [Frontend Architecture](#-frontend-architecture)
- [API Reference](#-api-reference)
- [Data Flow](#-data-flow)
- [Project Structure](#-project-structure)
- [Setup & Installation](#-setup--installation)
- [Environment Variables](#-environment-variables)
- [Tech Stack](#-tech-stack)

---

## 🌟 Overview

The **LLM Agent SAV** system is a fully autonomous, multi-agent AI platform designed to handle **After-Sales Vehicle (SAV)** customer support at scale for Stellantis brands (Peugeot, Citroën, Fiat, Jeep, Opel, etc.).

When a customer sends an email or message about a vehicle issue, the system:

1. **Parses** the raw email and detects embedded images
2. **Extracts** text & OCR from attachments
3. **Understands** the issue context, intent, and entities (VIN, mileage, fault type)
4. **Validates** business rules (VIN format, required fields)
5. **Matches** against a historical knowledge base via semantic RAG search
6. **Generates** a multilingual, structured AI response
7. **Escalates** or **relances** if validation fails

---

## 🏛️ System Architecture

```mermaid
graph TB
    subgraph "Frontend — React + Vite"
        A[Customer Portal<br/>UserPage.jsx] --> API_CLIENT
        B[Admin Panel<br/>AdminPage.jsx] --> API_CLIENT
        B --> C[Result Panel<br/>ResultPanel.jsx]
        B --> D[AI Pipeline UI<br/>GeneratingSteps]
        B --> E[Ticket Form<br/>TicketForm.jsx]
        B --> F[Ingest Panel<br/>IngestPanel.jsx]
        G[Header.jsx] --- A
        G --- B
    end

    subgraph "Browser Storage"
        LS[(localStorage<br/>tickets.js)]
    end

    API_CLIENT[API Client<br/>client.js] --> |HTTP REST| BACKEND

    subgraph "Backend — FastAPI"
        BACKEND[FastAPI App<br/>main.py] --> ROUTER[API Router]
        ROUTER --> PROC["/api/v1/process"]
        ROUTER --> INGEST["/api/v1/ingest"]
        ROUTER --> HEALTH["/api/v1/health"]
        PROC --> ORCH
    end

    subgraph "LangGraph Orchestrator"
        ORCH[Orchestrator<br/>orchestrator.py] --> A1
        A1 --> |image detected| A2
        A1 --> |no image| A3
        A2 --> A3
        A3 --> A4
        A4 --> |valid| A5
        A4 --> |invalid| A7
        A5 --> A6
        A6 --> DONE([✅ Final Response])
        A7 --> ESC([⚠️ Escalation])
    end

    subgraph "AI Agents"
        A1[Agent 1<br/>Intake & Reception]
        A2[Agent 2<br/>Vision OCR]
        A3[Agent 3<br/>Context & Intent]
        A4[Agent 4<br/>Validation Engine]
        A5[Agent 5<br/>Knowledge Matching]
        A6[Agent 6<br/>Response Generation]
        A7[Agent 7<br/>Relance / Escalation]
    end

    subgraph "Infrastructure Services"
        OLLAMA[🦙 Ollama<br/>Local LLM]
        CHROMA[(🗄️ ChromaDB<br/>Vector Store)]
        EMBED[📐 Embedding Service<br/>nomic-embed-text]
        RAG[📚 RAG Service]
        LANG[🌍 LangDetect]
        MINIO[📦 MinIO<br/>Object Storage]
        CV[👁️ OpenCV<br/>Image Processing]
    end

    A3 --> OLLAMA
    A5 --> CHROMA
    A5 --> EMBED
    A5 --> RAG
    A6 --> OLLAMA
    A2 --> CV
    A2 --> MINIO
    INGEST --> CHROMA
    INGEST --> EMBED
    B --> LS
```

---

## 🤖 AI Agent Pipeline

The orchestrator is built with **LangGraph** — a stateful graph that routes messages through agents conditionally based on the content.

```mermaid
flowchart LR
    START([📨 Raw Email]) --> A1

    A1["🔵 Agent 1\nIntake & Reception\nParse + Detect Image"]

    A1 -->|📷 Image detected| A2
    A1 -->|📝 Text only| A3

    A2["🟣 Agent 2\nVision OCR\nExtract text from image"]
    A2 --> A3

    A3["🟡 Agent 3\nContext & Intent\nExtract entities + classify"]
    A3 --> A4

    A4["🔴 Agent 4\nValidation Engine\nCheck VIN, completeness"]

    A4 -->|✅ Valid| A5
    A4 -->|❌ Missing info| A7

    A5["🟢 Agent 5\nKnowledge Matching\nSemantic RAG search"]
    A5 --> A6

    A6["⚡ Agent 6\nResponse Generation\nMultilingual LLM reply"]
    A6 --> DONE([✅ Generated Response])

    A7["⚠️ Agent 7\nRelance\nEscalate / request missing info"]
    A7 --> ESC([📋 Escalation Ticket])
```

### Global State (`SAVState`)

| Field | Type | Description |
|---|---|---|
| `email_brut` | `str` | Raw customer email text |
| `image_detectee` | `bool` | Whether an image/attachment was found |
| `image_path` | `str?` | Path to the image file if present |
| `texte_nettoye` | `str` | Cleaned, preprocessed message text |
| `donnees_ocr` | `dict?` | OCR data extracted from images |
| `categorie` | `str` | Inferred intent category |
| `entites` | `dict` | Extracted entities: VIN, model, mileage, year, fault type, urgency |
| `validation_status` | `bool` | Whether all required business fields are present |
| `elements_manquants` | `list[str]` | List of missing required elements |
| `template_match` | `str?` | Reasoning from Agent 5 knowledge search |
| `reponse_finale` | `str` | Final AI-generated response text |

---

## 🕵️ Agent Descriptions

### Agent 1 — Intake & Reception
**File:** `app/agents/agent1_intake.py`

The entry point for every customer message. Parses the raw email text, detects the presence of image attachments, and initialises the LangGraph state.

- **Input:** Raw email string
- **Output:** `texte_nettoye`, `image_detectee`, `image_path`

---

### Agent 2 — Vision OCR
**File:** `app/agents/agent2_vision.py`

Uses **OpenCV** and image processing techniques to extract text from vehicle inspection photos, repair manuals, or dashboard screenshots sent by customers.

- **Input:** `image_path`
- **Output:** `donnees_ocr` (structured OCR data)
- **Only runs if:** `image_detectee == True`

---

### Agent 3 — Context & Language Understanding
**File:** `app/agents/agent3_context.py`

The core **NLP agent**. Uses the local **Ollama LLM** to:
- Classify the intent (panne moteur, problème batterie, entretien, etc.)
- Extract named entities: VIN, model, year, mileage, fault type, urgency level
- Detect the customer's language (FR, EN, IT, DE, ES...)

- **Input:** `texte_nettoye`, `donnees_ocr`
- **Output:** `categorie`, `entites`

---

### Agent 4 — Validation Engine
**File:** `app/agents/agent4_validation.py`

A **rule-based validation agent** that checks whether all required fields are present and whether the VIN format is valid for the Stellantis protocol.

- **Input:** `entites`
- **Output:** `validation_status`, `elements_manquants`
- **Routes to:** Agent 5 (valid) or Agent 7 (invalid)

---

### Agent 5 — Historical Ticket Matching ⭐
**File:** `app/agents/agent5_matching.py`

The most sophisticated agent. Performs **semantic RAG search** against the ChromaDB knowledge base using enriched query vectors.

**Features:**
- Builds an enriched query from structured context + raw message
- Entity-aware **re-ranking**: boosts scores when VIN/model found in chunk metadata
- Assigns confidence tiers: `strong_match`, `weak_match`, `no_match`
- Configurable thresholds from `.env`

**Confidence Tiers:**

| Tier | Threshold | Meaning |
|---|---|---|
| `strong_match` | ≥ 0.8 | Case found with high confidence — full AI response |
| `weak_match` | ≥ 0.5 | Partial evidence — AI responds but suggests follow-up |
| `no_match` | < 0.5 | Novel ticket — response based on message only |

- **Input:** `entites`, `email_brut`
- **Output:** `template_match` (reasoning string with top match details)

---

### Agent 6 — Response Generation
**File:** `app/agents/agent6_response.py`

Synthesises all upstream data into a **final multilingual customer response** using the Ollama LLM (e.g., `mistral`, `llama3`). Adapts tone and content based on:
- Urgency level
- Validation status
- Matched knowledge base content
- Customer language

- **Input:** `entites`, `categorie`, `template_match`, `elements_manquants`
- **Output:** `reponse_finale`

---

### Agent 7 — Relance / Escalation
**File:** `app/agents/agent7_relance.py`

Handles cases where **validation failed** (missing VIN, incomplete info). Either sends a re-engagement message requesting missing details, or escalates to a human agent.

- **Only runs if:** `validation_status == False`

---

## ⚙️ Backend Services

```
app/services/
├── embeddings/       # OllamaEmbeddings (nomic-embed-text)
├── vectorstore/      # ChromaDB integration
├── rag/              # RAG search pipeline
├── llm/              # ChatOllama provider
├── lang/             # langdetect language detection
├── ingestion/        # Document chunking & indexing
├── response/         # Response formatting utilities
├── business_rules/   # Validation rule engine
├── storage/          # MinIO object storage client
└── ...
```

| Service | Technology | Purpose |
|---|---|---|
| LLM Provider | Ollama (`mistral`, `llama3`) | Text generation |
| Embeddings | `nomic-embed-text` via Ollama | Vector encoding |
| Vector Store | ChromaDB | Semantic similarity search |
| RAG | LangChain + ChromaDB | Knowledge retrieval pipeline |
| Language Detection | `langdetect` | Detect customer language code |
| Image Processing | OpenCV + NumPy | OCR pre-processing |
| Object Storage | MinIO | Store image attachments |
| Data Ingestion | LangChain text splitters | Chunk and index KB documents |

---

## 🖥️ Frontend Architecture

Built with **React 18 + Vite**. Single-page app with two views: Customer Portal and Admin Panel.

```mermaid
graph TD
    APP[App.jsx\nRouting + State] --> HEADER[Header.jsx\nBrand nav bar\nBrand selection]
    APP --> USER[UserPage.jsx\nCustomer submission form]
    APP --> ADMIN[AdminPage.jsx\nEmail inbox + AI pipeline]

    ADMIN --> RESULT[ResultPanel.jsx\nAI response display\nmetrics cards]
    ADMIN --> PIPELINE[GeneratingSteps\nVertical timeline\nwith icons]
    ADMIN --> FORM[TicketForm.jsx\nCreate / Edit ticket]
    ADMIN --> INGEST[IngestPanel.jsx\nKnowledge base upload]
    ADMIN --> KPIS[KPICards.jsx\nDashboard stats]

    subgraph "State Management"
        STORE[store/tickets.js\nlocalStorage CRUD]
    end

    subgraph "API Layer"
        CLIENT[api/client.js\nAxios + timeout config]
    end

    ADMIN --> STORE
    ADMIN --> CLIENT
    CLIENT --> |POST /api/v1/process| BACKEND[(Backend)]
```

### Key Components

| Component | File | Purpose |
|---|---|---|
| `AdminPage` | `AdminPage.jsx` | Main inbox — ticket list, filters, AI response view |
| `ResultPanel` | `ResultPanel.jsx` | AI response display: detected language, urgency, confidence score, draft |
| `GeneratingSteps` | Inside `AdminPage.jsx` | Animated vertical timeline showing 8-step AI pipeline |
| `TicketForm` | `TicketForm.jsx` | Create & edit new tickets with VIN, model, message |
| `IngestPanel` | `IngestPanel.jsx` | Upload CSV/JSONL to ingest into ChromaDB knowledge base |
| `KPICards` | `KPICards.jsx` | Dashboard statistics cards |
| `Header` | `Header.jsx` | Navigation, brand slider (all Stellantis brands), portal switch |
| `UserPage` | `UserPage.jsx` | Customer-facing message submission form |

### Custom UI Components

| Component | Description |
|---|---|
| `LangDropdown` | Custom language filter dropdown with country flags, checkmarks, slide animation |
| `DatePicker` | Styled date filter button with formatted display and inline clear |
| `GeneratingSteps` | 8-step animated vertical timeline pipeline with custom SVG icons per agent |
| `StepIcon` | Dynamic SVG icon renderer: mail, translate, brain, shield, search, send |

---

## 📡 API Reference

All endpoints are under the prefix: `/api/v1`

### `POST /process`
Process a customer ticket through the full 7-agent pipeline.

**Request Body:**
```json
{
  "customer_message": "Bonjour, ma Peugeot 208 ne démarre pas...",
  "vin": "VF3CCHNZ1HE123456",
  "model": "Peugeot 208",
  "mileage": 35000
}
```

**Response:**
```json
{
  "detected_language": "FR",
  "confidence_score": 0.82,
  "urgency": "High",
  "response_mode": "Standard",
  "ai_response": "Bonjour, nous avons bien reçu votre signalement...",
  "match_status": "strong_match",
  "reasoning": "High-confidence match found (82% similarity). Top source: 'ticket_2024_peugeot_208'..."
}
```

---

### `POST /ingest`
Upload a knowledge base CSV/JSONL file to index into ChromaDB.

**Request:** `multipart/form-data` with `file` field.

---

### `GET /health`
Health check endpoint.

```json
{ "status": "ok", "version": "1.0.0" }
```

---

## 🔄 Data Flow

```mermaid
sequenceDiagram
    participant U as 👤 User/Admin
    participant FE as ⚛️ React Frontend
    participant API as 🚀 FastAPI
    participant ORCH as 🎭 Orchestrator
    participant KB as 🗄️ ChromaDB
    participant LLM as 🦙 Ollama

    U->>FE: Submit ticket / click Generate
    FE->>API: POST /api/v1/process
    API->>ORCH: invoke(SAVState)
    ORCH->>ORCH: Agent 1 — Parse email
    ORCH->>ORCH: Agent 3 — Extract entities
    ORCH->>ORCH: Agent 4 — Validate VIN

    alt VIN valid
        ORCH->>KB: Semantic search (Agent 5)
        KB-->>ORCH: Top-K matched chunks
        ORCH->>LLM: Generate response (Agent 6)
        LLM-->>ORCH: AI response text
    else VIN invalid
        ORCH->>ORCH: Agent 7 — Escalate
    end

    ORCH-->>API: Final state
    API-->>FE: JSON response
    FE->>U: Display AI response + pipeline steps
```

---

## 📁 Project Structure

```
LLM-Agent-SAV/
│
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app factory
│   │   ├── core/
│   │   │   └── config.py              # Settings via pydantic-settings
│   │   ├── api/
│   │   │   └── router.py              # API route definitions
│   │   ├── agents/
│   │   │   ├── orchestrator.py        # LangGraph workflow
│   │   │   ├── agent1_intake.py       # Intake & reception
│   │   │   ├── agent2_vision.py       # OCR / image processing
│   │   │   ├── agent3_context.py      # Context & entity extraction
│   │   │   ├── agent4_validation.py   # Business rule validation
│   │   │   ├── agent5_matching.py     # Semantic RAG matching
│   │   │   ├── agent6_response.py     # LLM response generation
│   │   │   └── agent7_relance.py      # Escalation / relance
│   │   ├── services/
│   │   │   ├── embeddings/            # Ollama embedding provider
│   │   │   ├── vectorstore/           # ChromaDB client
│   │   │   ├── rag/                   # Retrieval pipeline
│   │   │   ├── llm/                   # ChatOllama provider
│   │   │   ├── lang/                  # Language detection
│   │   │   ├── ingestion/             # Document ingestion
│   │   │   ├── response/              # Response formatting
│   │   │   ├── business_rules/        # Validation rules
│   │   │   └── storage/               # MinIO client
│   │   └── schemas/
│   │       └── domain.py              # Pydantic models
│   ├── requirements.txt
│   ├── .env.example
│   └── tests/
│
└── frontend/
    ├── src/
    │   ├── App.jsx                    # Root with routing
    │   ├── components/
    │   │   ├── AdminPage.jsx          # Admin inbox + AI pipeline UI
    │   │   ├── AdminPage.css
    │   │   ├── ResultPanel.jsx        # AI response viewer
    │   │   ├── TicketForm.jsx         # Create/edit ticket form
    │   │   ├── IngestPanel.jsx        # KB upload
    │   │   ├── KPICards.jsx           # Dashboard stats
    │   │   ├── Header.jsx             # Navigation bar
    │   │   └── UserPage.jsx           # Customer portal
    │   ├── api/
    │   │   └── client.js              # Axios instance
    │   └── store/
    │       └── tickets.js             # LocalStorage CRUD helpers
    ├── index.html
    └── vite.config.js
```

---

## 🚀 Setup & Installation

### Prerequisites

| Tool | Version | Purpose |
|---|---|---|
| Python | 3.10+ | Backend runtime |
| Node.js | 18+ | Frontend build |
| Ollama | Latest | Local LLM & embeddings |
| ChromaDB | 0.5+ | Vector store (auto-started) |

### 1. Clone & Setup

```bash
git clone <repository-url>
cd LLM-Agent-SAV
```

### 2. Backend

```bash
cd backend

# Create & activate virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate      # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Start the API server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
# → http://localhost:5173
```

### 4. Ollama Models

```bash
# Pull the LLM for response generation
ollama pull mistral

# Pull the embedding model for RAG
ollama pull nomic-embed-text
```

---

## 🔧 Environment Variables

Create a `.env` file in the `backend/` directory:

```env
# Application
APP_ENV=development
API_PREFIX=/api/v1

# Ollama (Local LLM)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=mistral
EMBEDDING_MODEL=nomic-embed-text

# ChromaDB (Vector Store)
CHROMA_PERSIST_DIR=./data/chroma
CHROMA_COLLECTION_NAME=sav_tickets

# RAG Settings
TOP_K_RETRIEVAL=5
STRONG_MATCH_THRESHOLD=0.80
WEAK_MATCH_THRESHOLD=0.50

# MinIO (Object Storage — optional)
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=sav-images
```

---

## 🧰 Tech Stack

### Backend
| Technology | Role |
|---|---|
| **FastAPI** | REST API framework |
| **LangGraph** | Agent orchestration graph |
| **LangChain** | LLM + RAG utilities |
| **Ollama** | Local LLM inference (Mistral, LLaMA 3) |
| **ChromaDB** | Vector database for semantic search |
| **nomic-embed-text** | Text embedding model |
| **langdetect** | Language identification |
| **OpenCV** | Image preprocessing for OCR |
| **MinIO** | Object storage for attachments |
| **Pydantic v2** | Data validation & schemas |
| **uvicorn** | ASGI server |

### Frontend
| Technology | Role |
|---|---|
| **React 18** | UI framework |
| **Vite** | Build tool & dev server |
| **Axios** | HTTP client |
| **CSS Custom Properties** | Design tokens & theming |

---

## 🤝 Team

This project was developed as part of the Stellantis After-Sales AI Agent programme.  
Architecture orchestrated with **LangGraph**, serving **Stellantis SAV teams** across Europe.

---

<div align="center">

**Built with ❤️ for Stellantis SAV**  
`Peugeot • Citroën • Fiat • Opel • Vauxhall • Jeep • DS • Lancia • Alfa Romeo • Maserati`

</div>
