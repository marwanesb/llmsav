<div align="center">

# 🤖 LLM Agent SAV
### AI-Powered Customer Support Automation System

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)

*An intelligent multi-agent platform that automates customer email processing, validation, and response generation for After-Sales Service (SAV) teams.*

[Features](#-features) • [Architecture](#-architecture) • [Agents](#-agents) • [Installation](#-installation) • [Dashboard](#-dashboard) • [Roadmap](#-roadmap)

</div>

---

## 📌 Overview

The **LLM Agent SAV System** is an AI-powered platform designed to assist customer support teams in managing client requests efficiently. It processes incoming emails using a **multi-agent pipeline**, where each agent performs a specialized task — from understanding the request to generating a suggested reply.

Support agents interact via a **dashboard** where they can review emails, view AI-generated suggestions, and monitor the full processing pipeline in real time.

---

## ✨ Features

| Feature | Description |
|---|---|
| 📥 **Email Ingestion** | Automatically receives and parses customer emails |
| 🔍 **OCR Extraction** | Extracts text from PDF/image attachments |
| 🧠 **Intent Detection** | Identifies request type (SAV, Warranty, Info) |
| ✅ **Data Validation** | Validates VIN, mileage, and required fields |
| 🗂️ **Case Retrieval** | Finds similar past tickets and solutions |
| 💬 **Response Generation** | Suggests replies with confidence scores |
| 🔁 **Follow-up Automation** | Sends follow-up emails when data is missing |

---

## 🏗️ Architecture

The platform uses a **7-agent sequential pipeline** coordinated by an Orchestrator Agent:

```
📧 Incoming Email
       │
       ▼
┌─────────────────────┐
│  Orchestrator Agent │  ← Controls workflow & data flow
└──────────┬──────────┘
           │
    ┌──────▼──────┐
    │   Agent 1   │  📥 Email Reception
    └──────┬──────┘
    ┌──────▼──────┐
    │   Agent 2   │  🔍 OCR & Document Extraction
    └──────┬──────┘
    ┌──────▼──────┐
    │   Agent 3   │  🧠 Intent Detection & Entity Extraction
    └──────┬──────┘
    ┌──────▼──────┐
    │   Agent 4   │  ✅ Validation
    └──────┬──────┘
    ┌──────▼──────┐
    │   Agent 5   │  🗂️ Case Retrieval
    └──────┬──────┘
    ┌──────▼──────┐
    │   Agent 6   │  💬 Response Generation
    └──────┬──────┘
    ┌──────▼──────┐
    │   Agent 7   │  🔁 Follow-up (triggered if data missing)
    └─────────────┘
```

---

## 🤖 Agents

<details>
<summary><b>🎛️ Orchestrator Agent</b></summary>

Controls the entire workflow, ensures agents execute in the correct order, and manages data flow between agents.
</details>

<details>
<summary><b>Agent 1 — 📥 Email Reception</b></summary>

Receives incoming customer emails, extracts metadata, and sends content into the pipeline.
</details>

<details>
<summary><b>Agent 2 — 🔍 OCR & Document Extraction</b></summary>

Processes PDF and image attachments using OCR, extracts text, and merges it with the email body.
</details>

<details>
<summary><b>Agent 3 — 🧠 Intent Detection & Entity Extraction</b></summary>

Analyzes email content to identify the request type and extract key entities:

- **Request types:** SAV · Warranty · Information
- **Extracted entities:** VIN · Vehicle model · Mileage · Issue description · Customer info
</details>

<details>
<summary><b>Agent 4 — ✅ Validation</b></summary>

Validates data from Agent 3 — checks required fields, VIN format, and vehicle info.

```json
{
  "status": "validated",
  "missing_fields": [],
  "errors": []
}
```

> ⚠️ If data is missing, **Agent 7** (Follow-up) is automatically triggered.
</details>

<details>
<summary><b>Agent 5 — 🗂️ Case Retrieval</b></summary>

Searches historical support tickets for similar cases, suggests solutions, and references the knowledge base.
</details>

<details>
<summary><b>Agent 6 — 💬 Response Generator</b></summary>

Generates multiple suggested replies with confidence scores to assist agents in responding to customers.
</details>

<details>
<summary><b>Agent 7 — 🔁 Follow-Up Agent</b></summary>

Automatically sends follow-up emails when required information is missing:

```
Subject: Additional information required

Hello,
To process your request, we need additional information.
Please provide the missing details.

Best regards, Support Team
```
</details>

---

## 🖥️ Dashboard

The frontend dashboard gives support agents full visibility and control:

- **📋 Email List** — View all received emails with customer, subject, date, and status
- **📨 Email View** — Full email content, customer details, and attachments
- **💡 AI Suggestions** — Review, select, and send AI-generated reply suggestions
- **📊 Pipeline Visualization** — Monitor each agent's input, output, and processing status in real time

```
Agent 3 – Example Output
┌─────────────────────────────────┐
│ Input:  Customer email text     │
│ Output:                         │
│   Intent  → Mechanical issue    │
│   VIN     → extracted ✓         │
│   Model   → detected ✓          │
└─────────────────────────────────┘
```

---

## ⚙️ Tech Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python · FastAPI |
| **AI & Agents** | LangGraph · LangChain · OpenRouter |
| **Frontend** | React · TailwindCSS |
| **Infrastructure** | Docker · Docker Compose |

---

## 📁 Project Structure

```
SAV-support-system/
├── backend/
│   ├── agents/          # Individual agent implementations
│   ├── api/             # FastAPI routes
│   ├── models/          # Data models
│   ├── core/            # Core utilities & orchestrator
│   └── main.py
├── frontend/            # React dashboard
├── data/                # Sample data & knowledge base
├── docker/              # Docker configuration
├── requirements.txt
└── README.md
```

---

## 🚀 Installation

**1. Clone the repository**
```bash
git clone https://github.com/your-repository/sav-ai-support-system.git
cd sav-ai-support-system
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Run the backend server**
```bash
python main.py
```

---

## 🔮 Roadmap

- [ ] CRM integration
- [ ] ServiceNow ticket creation
- [ ] Semantic search across case history
- [ ] Sentiment analysis on incoming emails
- [ ] SLA risk prediction

---

## 👥 Contributors

This project is developed by a team building an AI-powered SAV automation system. Each team member is responsible for one or more agents in the pipeline.

---

<div align="center">
  <sub>Built with ❤️ using LangGraph, FastAPI, and React</sub>
</div>
