# LLM-Agent-SAV: Project Guidelines

## Project Overview
[cite_start]An AI-powered multi-agent system designed to automate the processing of automotive After-Sales Service (SAV) tickets[cite: 22, 28]. [cite_start]The system handles everything from email reception and OCR to business validation and automated response generation[cite: 22, 301].

## Multi-Agent Architecture
- [cite_start]**Agent 1 (Intake):** Language detection (FR/EN/AR), email parsing, and attachment routing[cite: 243, 309].
- [cite_start]**Agent 2 (Vision):** OCR for documents like "carte grise" or invoices using Claude/GPT Vision[cite: 250, 309].
- [cite_start]**Agent 3 (Context):** Semantic analysis, ticket classification, and entity extraction[cite: 257, 309].
- [cite_start]**Agent 4 (Validation):** Deterministic business rules and VIN ISO 3779 syntax validation[cite: 266, 309, 367].
- [cite_start]**Agent 5 (Matching):** Vector search (ChromaDB/Qdrant) for historical similarity and template selection[cite: 272, 309].
- [cite_start]**Agent 6 (Response):** Final email generation and ServiceNow ticket creation[cite: 280, 284, 309].
- [cite_start]**Agent 7 (Follow-up):** Automated personalized relance for missing data (limited to 1 attempt)[cite: 287, 300, 309].

## Technical Standards
- [cite_start]**Orchestration:** Managed via LangGraph for state management and flexible workflows[cite: 316, 317].
- [cite_start]**API Framework:** FastAPI for asynchronous performance and strong typing[cite: 316, 317].
- [cite_start]**LLMs:** Priority given to Claude 3.5 Sonnet for NLU and Vision tasks[cite: 316, 364].
- [cite_start]**Storage:** PostgreSQL for relational data, MinIO/S3 for traces, and ChromaDB for embeddings[cite: 309, 317].
- [cite_start]**Validation:** Always enforce strict VIN checking (no I, O, or Q characters; 17 characters total)[cite: 309, 347].

## Development Commands
- [cite_start]**Backend:** `uvicorn main:app --reload` [cite: 317]
- [cite_start]**Frontend:** `npm run dev` (React/Next.js) [cite: 317]
- [cite_start]**Environment:** Use `.env` for all API keys and configuration [cite: 323]
- [cite_start]**Containerization:** `docker-compose up` for local deployment [cite: 317]
- [cite_start]**Testing:** Evaluate agents against the "Golden Dataset" of ~100 representative emails[cite: 338, 352].

## Quality & Safety (KPIs)
- [cite_start]**Target Metrics:** Taux d'automatisation global, accuracy of VIN extraction, and processing time[cite: 355, 356, 370].
- [cite_start]**Security:** Implement data anonymization and PII masking for emails and phone numbers[cite: 327, 328].