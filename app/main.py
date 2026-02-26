import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.agents.response_refiner import ResponseRefiner
from app.config import get_settings
from app.memory.conversation_store import ConversationStore
from app.models import EmployerMessage
from app.tools.notification_tool import NotificationTool
from app.tools.unknown_detector import UnknownQuestionDetector

BASE_DIR = Path(__file__).parent

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

store = ConversationStore()
notifier = NotificationTool()
detector = UnknownQuestionDetector()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await store.initialize()
    logger.info("Career Assistant API started.")
    yield
    logger.info("Career Assistant API shutting down.")


app = FastAPI(
    title="Agentic Career Assistant",
    description="AI agent that communicates with potential employers on your behalf.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/employer-message")
async def handle_employer_message(message: EmployerMessage):
    """
    Main endpoint: receives an employer message, generates a response,
    evaluates it, refines if needed, and sends notifications.
    """
    logger.info("New message from %s (%s): %s", message.sender_name, message.company, message.subject)

    settings = get_settings()
    if not settings.gemini_api_key or len(settings.gemini_api_key) < 10:
        return JSONResponse(
            status_code=500,
            content={"detail": "Gemini API key is not configured. Add it to .env file."},
        )

    await notifier.notify_new_message(message.sender_name, message.company, message.subject)

    try:
        refiner = ResponseRefiner()
        agent_response, evaluation, retry_count = await refiner.process(message)
    except Exception as e:
        logger.error("Agent processing failed: %s", e)
        return JSONResponse(
            status_code=500,
            content={"detail": f"Agent processing failed: {str(e)}"},
        )

    needs_human, reason = detector.detect(message, agent_response)

    if needs_human:
        await notifier.notify_unknown_question(message.company, reason)
        await store.log_event("unknown_question", {
            "company": message.company,
            "sender": message.sender_name,
            "reason": reason,
        })

    await store.save_conversation(
        employer_name=message.sender_name,
        employer_email=message.sender_email,
        company=message.company,
        subject=message.subject,
        employer_message=message.body,
        agent_response=agent_response.draft_response,
        evaluation_score=evaluation.score,
        evaluation_details={
            "tone": evaluation.tone_score,
            "clarity": evaluation.clarity_score,
            "completeness": evaluation.completeness_score,
            "safety": evaluation.safety_score,
            "relevance": evaluation.relevance_score,
            "issues": evaluation.issues,
            "suggestions": evaluation.suggestions,
        },
        retry_count=retry_count,
        requires_human_review=needs_human,
        confidence_score=agent_response.confidence_score,
        message_type=agent_response.message_type.value,
    )

    if not needs_human:
        await notifier.notify_response_sent(message.company, evaluation.score)

    return {
        "status": "human_review_required" if needs_human else "response_sent",
        "response": agent_response.draft_response,
        "confidence_score": agent_response.confidence_score,
        "message_type": agent_response.message_type.value,
        "evaluation": {
            "score": evaluation.score,
            "tone_score": evaluation.tone_score,
            "clarity_score": evaluation.clarity_score,
            "completeness_score": evaluation.completeness_score,
            "safety_score": evaluation.safety_score,
            "relevance_score": evaluation.relevance_score,
            "issues": evaluation.issues,
            "approved": evaluation.approved,
        },
        "retry_count": retry_count,
        "requires_human_review": needs_human,
        "human_review_reason": reason if needs_human else None,
    }


@app.get("/conversations")
async def get_conversations():
    """Retrieve all conversation logs."""
    conversations = await store.get_all_conversations()
    return {"conversations": conversations}


@app.get("/conversations/{email}")
async def get_conversation_history(email: str):
    """Retrieve conversation history with a specific employer."""
    history = await store.get_conversation_history(email)
    return {"history": history}


@app.get("/events")
async def get_events(event_type: str | None = None):
    """Retrieve event logs, optionally filtered by type."""
    events = await store.get_event_logs(event_type)
    return {"events": events}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}
