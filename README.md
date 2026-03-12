LLM Agent SAV – AI Customer Support System
📌 Project Overview

The LLM Agent SAV System is an AI-powered platform designed to assist customer support teams in managing client requests efficiently.

The system processes incoming emails using a multi-agent architecture, where each agent performs a specific task such as:

understanding the customer's request

extracting important information

validating the data

retrieving relevant cases

generating suggested responses

Support agents interact with the system through a dashboard interface where they can review emails, view AI-generated suggestions, and follow the full processing pipeline.

🧠 System Architecture

The platform uses a multi-agent pipeline where each agent performs a specific role.

Email
  ↓
Agent 1 – Email Reception
  ↓
Agent 2 – OCR Extraction
  ↓
Agent 3 – Intent Detection & Entity Extraction
  ↓
Agent 4 – Validation
  ↓
Agent 5 – Case Retrieval
  ↓
Agent 6 – Response Generation
  ↓
Agent 7 – Follow-up

All agents are coordinated by an Orchestrator Agent.

🤖 Agents Description
Orchestrator Agent

Controls the workflow and ensures agents run in the correct order.

Responsibilities:

Coordinate agent execution

Manage the pipeline

Handle data flow between agents

Agent 1 — Email Reception

Receives incoming customer emails.

Responsibilities:

Retrieve customer emails

Extract metadata

Send email content to the pipeline

Agent 2 — OCR & Document Extraction

Extracts text from attachments such as images or PDFs.

Responsibilities:

OCR processing

Text extraction

Merge attachment text with email content

Agent 3 — Intent Detection & Entity Extraction

Analyzes the email to understand the customer's request.

Responsibilities:

Identify request type:

SAV

Warranty

Information

Extract entities such as:

VIN

Vehicle model

Mileage

Issue description

Customer information

Agent 4 — Validation Agent

Validates data extracted by Agent 3.

Responsibilities:

Check required fields

Validate VIN format

Validate vehicle information

Detect missing data

Example output:

{
  "status": "validated",
  "missing_fields": [],
  "errors": []
}

If information is missing, the system triggers Agent 7.

Agent 5 — Case Retrieval

Searches for similar past cases.

Responsibilities:

Retrieve similar support tickets

Suggest solutions

Provide knowledge base references

Agent 6 — Response Generator

Generates suggested replies for support agents.

Responsibilities:

Generate multiple response suggestions

Provide confidence scores

Assist agents in replying to customers

Agent 7 — Follow-Up Agent

Sends follow-up emails when information is missing.

Example:

Subject: Additional information required

Hello,

To process your request, we need additional information.

Please provide the missing details.

Best regards,
Support Team
🖥 Frontend Dashboard

The system provides a support dashboard for customer service agents.

Email List

Displays all received emails.

Information shown:

Customer

Subject

Date

Status

Email View

When an email is opened, the support agent can see:

Full email content

Customer details

Attachments

AI Suggested Replies

The system generates multiple response suggestions.

The agent can:

review suggestions

select one

send it to the customer

Pipeline Visualization

The dashboard also displays the AI processing pipeline.

For each step the user can see:

Input data

Output results

Processing status

Example:

Agent 3
Input: Customer email text

Output:
Intent → Mechanical issue
VIN → extracted
Vehicle model → detected
⚙️ Tech Stack
Backend

Python
FastAPI

AI & Agents

LangGraph
LangChain
OpenRouter (LLM API)

Frontend

React
TailwindCSS

Infrastructure

Docker
Docker Compose

📁 Project Structure
SAV-support-system
│
├── backend
│   ├── agents
│   ├── api
│   ├── models
│   ├── core
│   └── main.py
│
├── frontend
│
├── data
│
├── docker
│
├── requirements.txt
│
└── README.md
🚀 Installation

Clone the repository

git clone https://github.com/your-repository/sav-ai-support-system.git

Move into the project

cd sav-ai-support-system

Install dependencies

pip install -r requirements.txt

Run the backend server

python main.py
🔮 Future Improvements

Possible enhancements:

CRM integration

ServiceNow ticket creation

Semantic search

Sentiment analysis

SLA risk prediction

👥 Contributors

This project is developed by a team working on an AI-powered SAV automation system.

Each team member is responsible for developing one or more agents in the pipeline.