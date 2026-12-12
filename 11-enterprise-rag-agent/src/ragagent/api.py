"""REST API: POST /ask returns a grounded answer with its citations."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .service import get_agent

app = FastAPI(
    title="Enterprise RAG Agent",
    version="0.1.0",
    description="Ask questions about the engineering docs. Every answer is cited or refused.",
)


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500, examples=["How do I return a 404 error?"])


class Citation(BaseModel):
    number: int
    title: str
    url: str


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    refused: bool
    grounded: bool
    engine: str
    latency_ms: float
    trace: list[str]


@app.get("/health")
def health() -> dict:
    agent = get_agent()
    return {
        "status": "ok",
        "chunks": len(agent.retriever.chunks),
        "engine": agent.engine,
        "embedder": agent.retriever.embedder.name,
    }


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest) -> AskResponse:
    if not req.question.strip():
        raise HTTPException(status_code=422, detail="Question is empty")
    ans = get_agent().answer(req.question.strip())
    return AskResponse(
        answer=ans.text,
        citations=[Citation(number=s.number, title=s.chunk.header, url=s.chunk.url) for s in ans.cited_sources],
        refused=ans.refused,
        grounded=ans.grounded,
        engine=ans.engine,
        latency_ms=round(ans.latency_ms, 1),
        trace=ans.trace,
    )
