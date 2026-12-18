# AI Agent for Customer Support Ticket Triage & Resolution

**Inspired by:** Zendesk AI • Intercom Fin • Salesforce Einstein • Freshdesk Freddy

## Description
Complete AI Agent that automatically triages support tickets, assigns priority, uses tools (knowledge base, order lookup), and either auto-resolves or suggests replies for human agents.

## Features
- Intent classification
- Priority scoring (Low / Medium / High / Urgent)
- Tool calling (Knowledge Base search, Order Lookup)
- Auto-resolve / Suggest Reply / Escalate decisions
- Streamlit support dashboard

## How to Run
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your OpenAI key
streamlit run app.py
```

## GitHub
https://github.com/kbsksa2006/AI-Agent-Customer-Support-Ticket-Triage-Resolution
