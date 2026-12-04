"""FastAPI app: a chat page at / and POST /ask.

Run: uvicorn portfolio.api:app --reload
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import anthropic
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import assistant, qa_log
from .guard import MAX_QUESTION_CHARS, looks_like_injection, redact_pii, validate_question
from .profile import load_profile
from .ratelimit import RateLimiter

ROOT = Path(__file__).resolve().parent.parent
BLOCKED = "I can only answer questions about Venkatesh's experience, skills and projects."
UNAVAILABLE = "The assistant is unavailable right now. Please try again later."

app = FastAPI(title="AI Portfolio Assistant", docs_url=None, redoc_url=None)


@lru_cache
def get_profile():
    return load_profile(os.getenv("PROFILE_DIR", ROOT / "profile"))


@lru_cache
def get_log() -> qa_log.QALog:
    return qa_log.from_env()


@lru_cache
def get_limiter() -> RateLimiter:
    return RateLimiter(per_visitor=int(os.getenv("RATE_PER_VISITOR", "10")),
                       window=float(os.getenv("RATE_WINDOW_SECONDS", "600")),
                       daily_cap=int(os.getenv("RATE_DAILY_CAP", "300")))


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS)


class CitationOut(BaseModel):
    source: str
    quote: str


class AskResponse(BaseModel):
    answer: str
    grounded: bool
    citations: list[CitationOut]


def visitor_id(request: Request) -> str:
    # Behind a reverse proxy (Azure Container Apps, etc.) the client IP is in X-Forwarded-For.
    if os.getenv("TRUST_PROXY") == "1":
        fwd = request.headers.get("x-forwarded-for", "")
        if fwd:
            return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'")
    return response


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "profile_docs": len(get_profile())}


@app.post("/ask", response_model=AskResponse)
def ask(body: AskRequest, request: Request, background: BackgroundTasks):
    try:
        question = validate_question(body.question)
    except ValueError as e:
        raise HTTPException(422, str(e))

    refused = get_limiter().check(visitor_id(request))
    if refused:
        raise HTTPException(429, refused)

    logged_q = redact_pii(question)
    if looks_like_injection(question):
        background.add_task(get_log().record, logged_q, BLOCKED, False, "blocked: injection")
        return AskResponse(answer=BLOCKED, grounded=False, citations=[])

    try:
        result = assistant.ask(question, get_profile())
    except anthropic.APIError as e:
        print(f"[api] LLM call failed: {type(e).__name__}")
        background.add_task(get_log().record, logged_q, UNAVAILABLE, False, "error: llm")
        raise HTTPException(503, UNAVAILABLE)

    background.add_task(get_log().record, logged_q, result.text, result.grounded, "answered")
    return AskResponse(answer=result.text, grounded=result.grounded,
                       citations=[CitationOut(source=c.source, quote=c.quote) for c in result.citations])
