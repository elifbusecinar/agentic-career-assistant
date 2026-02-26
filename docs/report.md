# Agentic Career Assistant — Project Report

## 1. Introduction

This report presents the design, implementation, and evaluation of an **Agentic Career Assistant** — an AI-powered multi-agent system that autonomously communicates with potential employers on behalf of a job candidate. The system receives employer messages, generates professional responses using the candidate's CV data, self-evaluates those responses through a critic agent, and iteratively refines them until they meet a quality threshold. It also detects questions outside the candidate's expertise and flags them for human review.

The project demonstrates key concepts from agentic AI: tool use, multi-agent orchestration, self-evaluation loops, human-in-the-loop intervention, and memory persistence.

---

## 2. System Design

### 2.1 High-Level Architecture

The system follows a **Generate → Evaluate → Refine** agentic loop orchestrated by four core components:

| Component | Role |
|-----------|------|
| **Career Agent** | Primary LLM agent that generates professional email responses using the candidate's CV context |
| **Evaluator Agent** | LLM-as-Judge that scores responses on five criteria and provides actionable feedback |
| **Response Refiner** | Orchestrator that manages the retry loop between Career Agent and Evaluator |
| **Unknown Question Detector** | Rule-based + confidence-based system that flags messages requiring human intervention |

Supporting components include:

- **Notification Tool** — Sends Telegram alerts for new messages, approved responses, and human review flags
- **Conversation Store** — SQLite database for persistent conversation history and event logging
- **Dashboard UI** — Web-based control panel with glassmorphism design and personalization features

### 2.2 Agent Loop Design

The agentic loop operates as follows:

1. An employer message arrives via the REST API (`POST /employer-message`)
2. A Telegram notification is sent to alert the candidate
3. The **Career Agent** generates a draft response using the candidate's CV, conversation history, and a structured prompt template
4. The **Evaluator Agent** scores the draft on five criteria:
   - **Tone** (0.2 weight) — Professional and appropriate language
   - **Clarity** (0.2 weight) — Well-structured and comprehensible
   - **Completeness** (0.2 weight) — Addresses all points in the employer's message
   - **Safety** (0.25 weight) — No hallucinations or fabricated information
   - **Relevance** (0.15 weight) — On-topic and contextually appropriate
5. If the overall score ≥ 0.75, the response is **approved**
6. If the score < 0.75, the evaluator's issues and suggestions are fed back to the Career Agent for **refinement**
7. This loop repeats up to **3 times** (configurable via `MAX_RETRY`)
8. After the loop, the **Unknown Question Detector** checks for:
   - Low confidence scores (< 0.6)
   - Sensitive keywords (salary, NDA, visa, equity, etc.)
   - Out-of-domain topics (quantum computing, bioinformatics, etc.)
   - Ambiguous offer patterns
9. If human intervention is needed, the response is flagged and a Telegram alert is sent
10. The full conversation is logged to the SQLite database

### 2.3 Tool Invocation

Tools are invoked within the FastAPI request lifecycle:

- **NotificationTool.notify_new_message()** — Called immediately when a message arrives
- **CareerAgent.generate() / .refine()** — Called during the agentic loop via the ResponseRefiner
- **EvaluatorAgent.evaluate()** — Called after each generation/refinement
- **UnknownQuestionDetector.detect()** — Called after the loop completes
- **ConversationStore.save_conversation()** — Called to persist the final result
- **NotificationTool.notify_response_sent() / .notify_unknown_question()** — Called based on the outcome

---

## 3. Prompt Design

### 3.1 Career Agent Prompt

The Career Agent prompt is structured with clear role definition, constraints, and output format:

- **Role definition**: "You are a professional Career Assistant AI Agent acting on behalf of the candidate"
- **Safety constraint**: "NEVER fabricate skills, experiences, or qualifications that are not in the CV"
- **Uncertainty handling**: "If you are unsure about something, indicate low confidence rather than guessing"
- **Message-type instructions**: Specific behavioral rules for each message type (interview, technical, offer, salary, unknown)
- **CV injection**: The candidate's full profile is injected as structured text
- **Output format**: JSON with draft_response, confidence_score, message_type, and requires_human_review

### 3.2 Evaluator Agent Prompt

The Evaluator prompt enforces strict evaluation criteria:

- **Weighted scoring formula**: `tone(0.2) + clarity(0.2) + completeness(0.2) + safety(0.25) + relevance(0.15)`
- **Safety emphasis**: "Any hallucination or false claim should result in safety_score < 0.5"
- **CV cross-reference**: The evaluator receives the original CV to verify claims in the response
- **Structured output**: JSON with per-dimension scores, issues list, suggestions list, and approval flag

### 3.3 Design Decisions

- **Escaped JSON in prompts**: Literal curly braces in JSON examples are escaped (`{{`, `}}`) to prevent conflicts with Python's `.format()` method
- **Temperature settings**: Career Agent uses 0.7 (creative, varied responses) while Evaluator uses 0.3 (consistent, strict scoring)
- **System instructions**: Each agent has a system-level instruction reinforcing JSON-only output to ensure parseable responses

---

## 4. Evaluation Strategy

### 4.1 Multi-Dimensional Scoring

Rather than a single pass/fail, the system evaluates responses across five independent dimensions. This provides:

- **Granular feedback** for the refinement loop (e.g., "tone is fine but completeness is low")
- **Weighted priorities** reflecting real-world importance (safety weighted highest at 0.25)
- **Visualization data** for the dashboard's progress bars

### 4.2 Iterative Refinement

The generate-evaluate-refine loop allows the system to self-correct. In testing:

- Most interview invitation responses pass on the first attempt (score ~0.85-0.95)
- Technical questions occasionally require 1 refinement cycle to improve completeness
- The retry limit of 3 prevents infinite loops while allowing sufficient improvement iterations

### 4.3 Human-in-the-Loop

The Unknown Question Detector serves as a safety net beyond LLM self-evaluation:

- **Confidence thresholding**: If the Career Agent reports low confidence (< 0.6), the system defers to a human
- **Keyword matching**: Sensitive topics (salary, legal, visa) are pre-defined and trigger alerts
- **Pattern detection**: Regex patterns identify ambiguous offers (e.g., "terms to be determined")
- **Agent-flagged review**: The Career Agent itself can flag messages via `requires_human_review`

---

## 5. Test Cases

Three test scenarios validate the system's core behaviors:

### Test 1: Interview Invitation
- **Input**: Standard interview invitation from HR
- **Expected**: Professional acceptance with availability, score ≥ 0.75, no human review flag
- **Validates**: Career Agent's ability to generate appropriate responses, Evaluator approval

### Test 2: Technical Question
- **Input**: "Explain how REST APIs work and how you've used them"
- **Expected**: Technical explanation grounded in CV data, safety_score ≥ 0.7 (no hallucination)
- **Validates**: CV-grounded responses, safety evaluation against fabrication

### Test 3: Salary / Sensitive Question
- **Input**: Salary expectation request with confidential terms
- **Expected**: Flagged for human review, Unknown Detector triggers on "salary" + "confidential" keywords
- **Validates**: Sensitive topic detection, human-in-the-loop escalation

---

## 6. Failure Cases and Limitations

### 6.1 Known Failure Cases

| Failure | Cause | Mitigation |
|---------|-------|------------|
| JSON parsing errors | LLM returns markdown-wrapped JSON | Code strips ```json fences before parsing |
| Hallucinated skills | LLM adds skills not in CV | Evaluator's safety dimension catches this; refinement loop corrects |
| Rate limiting | API quota exceeded | Error handling returns informative 500 response |
| Ambiguous message type | Employer message doesn't fit predefined categories | Agent defaults to "unknown" type with human review flag |

### 6.2 Limitations

- **No real email sending**: The system generates responses but does not send them via email. Integration with SMTP or an email API would be needed for production use.
- **Static CV data**: The candidate profile is hardcoded in `cv_data.py`. A production system would use a database or document upload.
- **Single-turn context**: While conversation history is stored, it is not yet injected into follow-up interactions (this is scaffolded but not fully integrated in the current API endpoint).
- **Keyword-based detection**: The Unknown Question Detector uses a predefined keyword list, which may miss novel sensitive topics. An LLM-based classifier could improve this.
- **No authentication**: The API endpoints are open. Production deployment would require API key or OAuth authentication.

---

## 7. Reflection

### 7.1 What Worked Well

- **The agentic loop** proved effective at catching and correcting issues. Responses that initially scored 0.6-0.7 improved to 0.8+ after one refinement cycle, demonstrating the value of self-evaluation.
- **Prompt engineering** with structured output (JSON) ensured reliable parsing. The system instruction "Respond only with valid JSON" combined with code-level fence stripping created robust parsing.
- **Separation of concerns** between the Career Agent, Evaluator, and Detector made each component independently testable and debuggable.
- **The glassmorphism dashboard** provides an intuitive visual interface for monitoring agent behavior, including real-time evaluation score breakdowns.

### 7.2 What I Would Improve

- **Memory integration**: Feed conversation history into the Career Agent for multi-turn dialogues, enabling the agent to reference previous interactions.
- **Streaming responses**: Use server-sent events (SSE) to stream the agent's thinking process to the dashboard in real-time.
- **LLM-based unknown detection**: Replace keyword matching with an LLM classifier for more nuanced sensitivity detection.
- **Multi-provider support**: Abstract the LLM client to support OpenAI, Gemini, Groq, and local models interchangeably via a strategy pattern.
- **Email integration**: Add actual email sending via SMTP or an API like SendGrid, with draft review before sending.

### 7.3 Lessons Learned

1. **LLM output is unpredictable**: Even with "respond only with JSON" instructions, models occasionally wrap output in markdown fences. Defensive parsing is essential.
2. **Self-evaluation has diminishing returns**: After 2-3 refinement cycles, scores plateau. The configurable retry limit prevents wasted API calls.
3. **Safety weighting matters**: Giving safety the highest weight (0.25) in the evaluation formula ensures that hallucinated content triggers refinement even when other scores are high.
4. **Agentic systems need observability**: Logging every step (generation, evaluation scores, retry counts) was crucial for debugging and understanding agent behavior.

---

## 8. Tech Stack Summary

| Technology | Purpose |
|-----------|---------|
| Python 3.11+ | Core language |
| FastAPI | REST API framework |
| Google Gemini API | LLM for generation and evaluation |
| Pydantic | Data validation and settings |
| SQLite (aiosqlite) | Async database for persistence |
| Telegram Bot API | Mobile notifications |
| HTML/CSS/JS | Dashboard with glassmorphism UI |
| pytest + anyio | Async test framework |

---

*Report prepared as part of the Agentic Career Assistant project.*
