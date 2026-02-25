# Agentic Career Assistant

An AI agent system that communicates with potential employers on your behalf. It generates professional responses, self-evaluates them, detects unknown/sensitive questions, and sends mobile notifications via Telegram.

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

## Components

| Component | File | Description |
|---|---|---|
| Career Agent | `app/agents/career_agent.py` | Generates professional responses using CV context |
| Evaluator Agent | `app/agents/evaluator_agent.py` | LLM-as-Judge scoring system |
| Response Refiner | `app/agents/response_refiner.py` | Orchestrates generate → evaluate → refine loop |
| Notification Tool | `app/tools/notification_tool.py` | Telegram Bot API notifications |
| Unknown Detector | `app/tools/unknown_detector.py` | Confidence + keyword-based detection |
| Conversation Store | `app/memory/conversation_store.py` | SQLite-backed conversation history |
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
- `OPENAI_API_KEY` — Your OpenAI API key
- `TELEGRAM_BOT_TOKEN` — Telegram bot token (from @BotFather)
- `TELEGRAM_CHAT_ID` — Your Telegram chat ID

### 3. Run the Server

```bash
uvicorn app.main:app --reload --port 8000
```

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
| `POST` | `/employer-message` | Process an employer message |
| `GET` | `/conversations` | List all conversation logs |
| `GET` | `/conversations/{email}` | History with specific employer |
| `GET` | `/events` | Event logs (unknown questions, etc.) |
| `GET` | `/health` | Health check |

## Test Cases

Run the test suite:

```bash
pip install pytest anyio
pytest tests/test_cases.py -v
```

Three required test cases:
1. **Interview Invitation** — Agent accepts, provides availability
2. **Technical Question** — Clear REST API explanation from CV context
3. **Unknown/Salary Question** — Triggers human review + notification

## Tech Stack

- **Python 3.11+**
- **FastAPI** — REST API backend
- **OpenAI API** — LLM for response generation and evaluation
- **Telegram Bot API** — Mobile notifications
- **SQLite** — Conversation and event logging
- **Pydantic** — Data validation

## Project Structure

```
agentic-career-assistant/
├── app/
│   ├── main.py                  # FastAPI application
│   ├── config.py                # Settings management
│   ├── models.py                # Pydantic data models
│   ├── cv_data.py               # Candidate CV context
│   ├── agents/
│   │   ├── career_agent.py      # Primary response agent
│   │   ├── evaluator_agent.py   # Self-critic judge agent
│   │   └── response_refiner.py  # Generate-evaluate-refine loop
│   ├── tools/
│   │   ├── notification_tool.py # Telegram notifications
│   │   └── unknown_detector.py  # Confidence & keyword detection
│   ├── prompts/
│   │   ├── career_prompt.txt    # Career agent prompt template
│   │   └── evaluator_prompt.txt # Evaluator prompt template
│   └── memory/
│       └── conversation_store.py # SQLite conversation storage
├── tests/
│   └── test_cases.py            # 3 required test cases
├── architecture/                # Diagrams
├── requirements.txt
├── .env.example
└── README.md
```
