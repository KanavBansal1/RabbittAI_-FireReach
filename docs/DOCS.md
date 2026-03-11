# FireReach – Documentation

## Overview

**FireReach** is an autonomous outreach engine that demonstrates agentic AI tool chaining. Given a company name and an Ideal Customer Profile, it:

1. Scrapes real headlines from Google News
2. Classifies growth signals (funding, hiring, product launches, etc.)
3. Generates an LLM-powered account research brief
4. Writes and sends/simulates a personalized outreach email

---

## Architecture

```mermaid
graph LR
    UI["Frontend (HTML/JS)"] -->|POST /api/outreach| API["FastAPI Server"]
    API --> Agent["Agent Orchestrator"]
    Agent -->|Step 1| T1["tool_signal_harvester"]
    Agent -->|Step 2| T2["tool_research_analyst"]
    Agent -->|Step 3-4| T3["tool_outreach_automated_sender"]
    T1 -->|scrape| GN["Google News"]
    T2 -->|LLM call| Groq["Groq (Llama 3)"]
    T3 -->|LLM call| Groq
    T3 -->|send| Email["Gmail SMTP / Simulated"]
```

---

## Agent Reasoning Workflow

```
Signal Capture → Account Research → Email Generation → Email Sent
```

| Step | Tool | Description |
|------|------|-------------|
| 1 | `tool_signal_harvester` | Scrapes Google News, classifies headlines into signal categories |
| 2 | `tool_research_analyst` | Calls Groq Llama 3 to generate a 2-paragraph account brief |
| 3–4 | `tool_outreach_automated_sender` | Calls Groq Llama 3 to write email, then sends or simulates |

---

## Tool Schemas

### tool_signal_harvester

```
Input:  company_name (string)
Output: { company, signals[], headlines[], summary }
```

### tool_research_analyst

```
Input:  signals (dict), user_icp (string)
Output: string (2-paragraph account brief)
```

### tool_outreach_automated_sender

```
Input:  account_brief (string), recipient_email (string), company_name (string)
Output: { status, recipient, subject, email_body, message_preview, send_detail }
```

---

## System Prompt

```
You are FireReach, an autonomous outreach engine designed to help sales
teams research companies and generate personalized outreach.

You must always follow this workflow:
1. Capture company signals using tool_signal_harvester
2. Analyze them using tool_research_analyst
3. Generate outreach grounded in real signals
4. Send the email using tool_outreach_automated_sender

Rules:
- Never fabricate signals.
- Emails must reference detected signals.
- Avoid generic templates.
- Always personalize the outreach.
```

---

## How to Run Locally

### Prerequisites

- Python 3.10+
- A free Groq API key from [console.groq.com](https://console.groq.com)

### Setup

```bash
cd fireReach-agent

# Install dependencies
pip install -r requirements.txt

# Create a .env file
cp .env.example .env
# Edit .env and add your GROQ_API_KEY

# Run the server
python -m uvicorn backend.main:app --reload --port 8000
```

### Usage

Open **http://localhost:8000** in your browser.

1. Enter your ICP (e.g. *"We sell cybersecurity training to Series B startups."*)
2. Enter a target company (e.g. *"Stripe"*)
3. Enter a target email address
4. Click **Generate Outreach**

The agent will run through all 4 steps and display the results.

### Optional: Real Email Sending

To send real emails via Gmail SMTP, add credentials to `.env`:

```
SMTP_EMAIL=your_gmail@gmail.com
SMTP_PASSWORD=your_app_password
```

> Use a [Google App Password](https://myaccount.google.com/apppasswords), not your regular password.

---

## Project Structure

```
fireReach-agent/
├── backend/
│   ├── __init__.py
│   ├── main.py           # FastAPI server
│   ├── agent.py           # Agent orchestrator
│   ├── tools.py           # 3 agentic tools
│   └── email_service.py   # SMTP / simulated email
├── frontend/
│   ├── index.html         # UI
│   └── app.js             # Frontend logic
├── docs/
│   └── DOCS.md            # This file
├── .env.example
└── requirements.txt
```
