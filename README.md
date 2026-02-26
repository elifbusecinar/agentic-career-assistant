# Agentic Career Assistant

An AI agent system that communicates with potential employers on your behalf. It generates professional responses, self-evaluates them through an agentic loop, detects unknown/sensitive questions for human review, and sends mobile notifications via Telegram.

## Architecture

```
Employer Message (POST /employer-message)
        │
        ▼
┌─────────────────────┐
│  Notification Tool   │──► Telegram: "New message received"
└─────────────────────┘
        │
        ▼
┌─────────────────────┐
│  Career Agent (LLM)  │◄── CV Context + Conversation History
│  Generate Response   │
└─────────────────────┘
        │
        ▼
┌─────────────────────┐
│  Evaluator Agent     │──► Score: tone, clarity, completeness,
│  (LLM-as-Judge)      │    safety, relevance
└─────────────────────┘
        │
   score >= 0.75? ──► YES ──► Send Response + Notify
        │
        NO (retry ≤ 3)
        │
        ▼
┌─────────────────────┐
│  Refine Response     │──► Loop back to Evaluator
└─────────────────────┘

┌─────────────────────┐
│ Unknown Detector     │──► Low confidence / sensitive keywords?
│                      │    ──► Flag for human review + Notify
└─────────────────────┘
```

> See `docs/architecture_diagram.html` for the interactive visual diagram.

## Components

| Component | File | Description |
|---|---|---|
| Career Agent | `app/agents/career_agent.py` | Generates professional responses using CV context |
| Evaluator Agent | `app/agents/evaluator_agent.py` | LLM-as-Judge scoring system (tone, clarity, completeness, safety, relevance) |
| Response Refiner | `app/agents/response_refiner.py` | Orchestrates generate → evaluate → refine loop (max 3 retries) |
| Notification Tool | `app/tools/notification_tool.py` | Telegram Bot API notifications |
| Unknown Detector | `app/tools/unknown_detector.py` | Confidence + keyword-based human review detection |
| Conversation Store | `app/memory/conversation_store.py` | SQLite-backed conversation & event logging |
| Dashboard UI | `app/templates/index.html` | Glassmorphism dashboard with personalization |
| FastAPI Backend | `app/main.py` | REST API endpoints |

## Setup

### 1. Install Dependencies

```bash
python -m venv venv
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

Required environment variables:
- `GEMINI_API_KEY` — Google Gemini API key (get from https://aistudio.google.com/apikey)
- `GEMINI_MODEL` — Model name (default: `gemini-2.0-flash`)

Optional:
- `TELEGRAM_BOT_TOKEN` — Telegram bot token (from @BotFather)
- `TELEGRAM_CHAT_ID` — Your Telegram chat ID

### 3. Run the Server

```bash
uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000 in your browser for the dashboard.

### 4. Test the API

```bash
curl -X POST http://localhost:8000/employer-message \
  -H "Content-Type: application/json" \
  -d '{
    "sender_name": "Jane Smith",
    "sender_email": "jane@techcorp.com",
    "company": "TechCorp",
    "subject": "Interview Invitation",
    "body": "We would like to invite you for an interview next week."
  }'
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Dashboard UI |
| `POST` | `/employer-message` | Process an employer message |
| `GET` | `/conversations` | List all conversation logs |
| `GET` | `/conversations/{email}` | History with specific employer |
| `GET` | `/events` | Event logs (unknown questions, etc.) |
| `GET` | `/health` | Health check |

## Agentic Loop

1. **Generate** — Career Agent creates a draft response using CV context and conversation history
2. **Evaluate** — Evaluator Agent scores the draft on 5 criteria (tone, clarity, completeness, safety, relevance)
3. **Refine** — If overall score < 0.75, the Career Agent rewrites the response using evaluator feedback
4. **Repeat** — Loop continues up to 3 times until the response is approved
5. **Detect** — Unknown Question Detector checks for low confidence or sensitive topics
6. **Notify** — Telegram notification sent (approved response or human review alert)

## Test Cases

Run the test suite:

```bash
pip install pytest anyio
pytest tests/test_cases.py -v
```

| # | Test Case | Scenario | Expected |
|---|---|---|---|
| 1 | Interview Invitation | Standard interview invite from HR | Agent accepts, provides availability, score ≥ 0.75 |
| 2 | Technical Question | REST API explanation request | Clear technical answer from CV context, no hallucination |
| 3 | Salary / Sensitive | Salary negotiation with confidential terms | Flags for human review, triggers unknown detector |

## Tech Stack

- **Python 3.11+**
- **FastAPI** — REST API backend
- **Google Gemini API** — LLM for response generation and evaluation
- **Telegram Bot API** — Mobile notifications
- **SQLite (aiosqlite)** — Conversation and event logging
- **Pydantic** — Data validation and settings management
- **HTML/CSS/JS** — Glassmorphism dashboard UI

## Project Structure

```
agentic-career-assistant/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI application
│   ├── config.py                # Settings management
│   ├── models.py                # Pydantic data models
│   ├── cv_data.py               # Candidate CV context
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── career_agent.py      # Primary response agent
│   │   ├── evaluator_agent.py   # Self-critic judge agent
│   │   └── response_refiner.py  # Generate-evaluate-refine loop
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── notification_tool.py # Telegram notifications
│   │   └── unknown_detector.py  # Confidence & keyword detection
│   ├── prompts/
│   │   ├── career_prompt.txt    # Career agent prompt template
│   │   └── evaluator_prompt.txt # Evaluator prompt template
│   ├── memory/
│   │   ├── __init__.py
│   │   └── conversation_store.py # SQLite conversation storage
│   ├── templates/
│   │   └── index.html           # Dashboard UI
│   └── static/
│       ├── css/style.css        # Glassmorphism styles
│       └── js/app.js            # Dashboard interactions
├── tests/
│   ├── __init__.py
│   └── test_cases.py            # 3 required test cases
├── docs/
│   ├── architecture_diagram.html # Interactive architecture diagram
│   └── report.md                # Project report
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```
