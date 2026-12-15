"""
SeekAI REST API (FastAPI) - the same RAG pipeline as the Streamlit app, exposed
so any frontend or service can integrate it.

Run:  uvicorn api:app --reload --port 8000
Docs: http://localhost:8000/docs
"""

import json
import os
import tempfile
import uuid
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from backend import (
    MAX_FILE_MB,
    SUPPORTED_EXTENSIONS,
    answer_question,
    delete_session_documents,
    list_session_files,
    run_janitor,
    upsert_documents,
)

@asynccontextmanager
async def lifespan(_: FastAPI):
    run_janitor(max_age_hours=24)  # retention cleanup on startup
    yield


app = FastAPI(title="SeekAI API", version="2.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class ChatTurn(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    history: Optional[list[ChatTurn]] = None


class SourceOut(BaseModel):
    file_name: str
    page: Optional[str]
    score: float
    text: str


class ClaimOut(BaseModel):
    text: str
    block: Optional[int]
    quote: str
    calc: str = ""
    verified: bool
    reason: str = ""
    critic: str = "not run"   # checked | unavailable | not run


class QueryResponse(BaseModel):
    answer: str
    standalone_question: Optional[str]
    sources: list[SourceOut]
    timings_ms: dict
    # v2 pipeline only (empty / null with SEEKAI_PIPELINE=legacy)
    claims: list[ClaimOut] = []
    confidence: Optional[float] = None
    route: Optional[str] = None
    refusal_reason: Optional[str] = None
    threshold: Optional[float] = None


@app.get("/health")
def health() -> dict:
    from backend import get_pipeline

    cfg = get_pipeline().cfg
    return {"status": "ok", "pipeline": cfg.name, "retrieval": cfg.retrieval, "top_k": cfg.top_k,
            "verify": cfg.verify and cfg.generation == "claims", "critic": cfg.critic}


@app.post("/sessions")
def create_session() -> dict:
    return {"session_id": str(uuid.uuid4())}


@app.post("/sessions/{session_id}/documents")
async def upload_document(session_id: str, file: UploadFile = File(...)) -> dict:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(415, f"Unsupported file type '{ext}'.")

    data = await file.read()
    if len(data) > MAX_FILE_MB * 1024 * 1024:
        raise HTTPException(413, f"File exceeds {MAX_FILE_MB} MB.")

    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        tmp.write(data)
        path = tmp.name
    try:
        return upsert_documents(path, session_id, file_name=file.filename)
    except ValueError as e:
        raise HTTPException(422, str(e))
    finally:
        os.remove(path)


@app.get("/sessions/{session_id}/documents")
def get_documents(session_id: str) -> dict:
    return {"files": list_session_files(session_id)}


@app.post("/sessions/{session_id}/query", response_model=QueryResponse)
def query(session_id: str, req: QueryRequest) -> QueryResponse:
    history = [t.model_dump() for t in req.history] if req.history else None
    result = answer_question(req.question, session_id, history=history, stream=False)
    return QueryResponse(
        answer=result.answer,
        standalone_question=result.standalone_question,
        sources=[SourceOut(**s.__dict__) for s in result.sources],
        timings_ms=result.timings_ms,
        claims=[ClaimOut(**c) for c in result.claims],
        confidence=result.confidence,
        route=result.route,
        refusal_reason=result.refusal_reason,
        threshold=result.threshold,
    )


@app.post("/sessions/{session_id}/query/stream")
def query_stream(session_id: str, req: QueryRequest) -> StreamingResponse:
    """
    Streams the answer as NDJSON lines:
      {"type": "meta",  "standalone_question", "sources", "timings_ms",
                        "claims", "confidence", "route", "refusal_reason", "threshold"}
      {"type": "token", "text": "..."}            (repeated)
      {"type": "done",  "timings_ms": {...}}
    """
    history = [t.model_dump() for t in req.history] if req.history else None
    result = answer_question(req.question, session_id, history=history, stream=True)

    def events():
        meta = {
            "type": "meta",
            "standalone_question": result.standalone_question,
            "sources": [s.__dict__ for s in result.sources],
            "timings_ms": dict(result.timings_ms),
            "claims": result.claims,
            "confidence": result.confidence,
            "route": result.route,
            "refusal_reason": result.refusal_reason,
            "threshold": result.threshold,
        }
        yield json.dumps(meta) + "\n"
        tokens = [result.answer] if isinstance(result.answer, str) else result.answer
        for token in tokens:
            yield json.dumps({"type": "token", "text": token}) + "\n"
        yield json.dumps({"type": "done", "timings_ms": result.timings_ms}) + "\n"

    return StreamingResponse(events(), media_type="application/x-ndjson")


# --- Evaluation reports (read-only, for the dashboard) -------------------------
REPORTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval", "reports")


@app.get("/evals")
def list_evals() -> dict:
    """Summaries of every eval report in eval/reports (no per-question rows)."""
    out = []
    if os.path.isdir(REPORTS_DIR):
        for name in sorted(os.listdir(REPORTS_DIR)):
            if name.endswith(".json"):
                with open(os.path.join(REPORTS_DIR, name), encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict) and "summary" in data:
                    out.append({"name": name[:-5], **data["summary"]})
    return {"reports": out}


@app.get("/evals/{name}")
def get_eval(name: str) -> dict:
    if not name.replace("-", "").replace("_", "").replace(".", "").isalnum():
        raise HTTPException(400, "Bad report name.")
    path = os.path.join(REPORTS_DIR, name + ".json")
    if not os.path.exists(path):
        raise HTTPException(404, "No such report.")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@app.delete("/sessions/{session_id}")
def delete_session(session_id: str) -> dict:
    delete_session_documents(session_id)
    return {"deleted": session_id}
