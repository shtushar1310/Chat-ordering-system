import os
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.agent import build_agent, run_approval, run_chat

load_dotenv()

app = FastAPI(title="Order Agent AI Integration")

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

    from langchain.chat_models import init_chat_model

    model = init_chat_model(model_name)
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

