import os
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.agent import build_agent, run_approval, run_chat

load_dotenv()

app = FastAPI(title="Order Agent AI Integration")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_agent: Any | None = None


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    thread_id: str = Field(min_length=1)


class ChatResponse(BaseModel):
    reply: str
    needs_approval: bool


class ApproveRequest(BaseModel):
    thread_id: str = Field(min_length=1)
    approved: bool


class ApproveResponse(BaseModel):
    reply: str


def set_agent(agent: Any) -> None:
    """Allow tests to inject a pre-built agent using a fake model."""
    global _agent
    _agent = agent


def get_agent() -> Any:
    """Return the active agent, lazily initializing from LLM_MODEL if needed."""
    global _agent
    if _agent is not None:
        return _agent

    model_name = os.getenv("LLM_MODEL", "").strip()
    if not model_name:
        raise HTTPException(
            status_code=503,
            detail="LLM_MODEL is not configured in .env",
        )

    model_provider = os.getenv("LLM_PROVIDER", "").strip() or None
    from langchain.chat_models import init_chat_model

    try:
        model = init_chat_model(model_name, model_provider=model_provider)
    except (ValueError, ImportError) as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Could not initialize LLM_MODEL '{model_name}': {exc}",
        ) from exc

    _agent = build_agent(model)
    return _agent


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": f"HTTP_{exc.status_code}", "message": str(exc.detail)}},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    message = "; ".join(
        f"{'.'.join(str(part) for part in err['loc'])}: {err['msg']}"
        for err in exc.errors()
    )
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "VALIDATION_ERROR", "message": message}},
    )


@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    """Process a user chat message for the given thread_id."""
    agent = get_agent()
    result = run_chat(agent, thread_id=payload.thread_id, message=payload.message)
    return ChatResponse(**result)


@app.post("/chat/approve", response_model=ApproveResponse)
def approve(payload: ApproveRequest) -> ApproveResponse:
    """Approve or reject a pending cancel_order action."""
    agent = get_agent()
    result = run_approval(agent, thread_id=payload.thread_id, approved=payload.approved)
    return ApproveResponse(**result)

