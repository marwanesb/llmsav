------------------------------------------------
cd LLM-Agent-SAV\frontend ;

npm run dev   
------------------------------------------------
cd LLM-Agent-SAV\backend  ;

.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
------------------------------------------------
# 1. Stage all changes
git add -A

# 2. Commit with a message describing what you changed
git commit -m "your message here"

# 3. Push to GitHub
git push


# Agent 5 Oussama: Executive Pitch & Walkthrough

*(Note: This document is written as a script/speech for presenting the Agent 5 project to management and stakeholders.)*

---

### Introduction
"Good morning, everyone. Thank you for joining me today. I'm excited to present **Agent 5**, our new Retrieval-Augmented Generation—or RAG—engine, specifically designed for our Service Après-Vente (SAV) Automotive department. 

What you are looking at in this project folder is a standalone, fully-functional microservice. We built this to solve a very specific, high-value problem: **How do we respond to customer vehicle issues instantly, accurately, and safely, while perfectly matching their language?**"

### The Problem
"Traditionally, when a customer submits a ticket—let's say they're stranded and their BMW's dashboard is flashing—a human agent has to read the ticket, figure out the language, dig through historical cases or massive PDF manuals, and then draft a response. This process is slow, prone to inconsistency, and expensive at scale. Worse, if a new agent gives the wrong technical advice, it's a huge liability."

### The Solution: Agent 5
"This is where Agent 5 comes in. Agent 5 acts as our intelligent matching and response automation layer. We've stripped out the bloat and built a sleek, modern, Python-based architecture powered entirely by Google's Gemini AI and a local vector database called Chroma.

Let me walk you through exactly how it works under the hood:"

### How It Works (The Technical Flow Simplified)
1. **Intelligent Ingestion:** "First, we feed Agent 5 our approved SAV guidelines and historical resolved tickets. The system chops these documents up and stores them as mathematical vectors. This means it understands the *meaning* of the text, not just keywords."
2. **Context Extraction:** "When a new customer email comes in, Agent 5 instantly reads it. It doesn't just pass it along; it uses Gemini to intelligently extract the critical entities—like the Vehicle Identification Number (VIN), the car model, and the urgency of the issue."
3. **Semantic Matching:** "Next, it searches our vector database for similar past issues. It asks: *'Have we seen this exact BMW battery issue before? What was the approved solution?'*"
4. **The Safeguards (Crucial for Business):** "This is the most important part for our risk management. We built deterministic business rules into the code. If Agent 5 finds a **Strong Match**, it proceeds to draft a full solution. But if it only finds a **Weak Match**, or if the customer forgot to include their car model, the system *will not guess*. It gracefully shifts modes and drafts a polite follow-up asking the customer for the missing information. It escalates to a human if it's unsure."
5. **Multilingual Generation:** "Finally, it drafts the response. We integrated automatic language detection. If the customer wrote to us in Spanish, the final drafted solution—based on our French or English manuals—will be perfectly translated and generated in professional Spanish."

### The Business Value (ROI)
"So, what does this mean for our bottom line?
*   **Speed:** Ticket resolution times drop from hours to seconds.
*   **Consistency & Safety:** We eliminate human error in technical advice because the AI is restricted to only using our approved manuals as evidence.
*   **Cost Efficiency:** It runs locally and lightweight. We've built an autonomous system that scales without linearly adding headcount.
*   **Customer Satisfaction:** The customer feels heard immediately, in their native language."

### Conclusion & Demo
"For this MVP, we didn't just build the backend engine. We also built a modern, premium web dashboard that you can see running locally on my machine. It allows us to monitor the AI's health, ingest new knowledge files on the fly, and even simulate customer tickets to watch the AI's reasoning in real-time.

I'd love to show you a live demonstration. Let's put in a test ticket and watch Agent 5 go to work." 

---
*(End of pitch. Switch to the Streamlit UI at `http://localhost:8502` to begin the live demo)*
