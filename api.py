"""
SeekAI REST API (FastAPI) for the React frontend and service integrations.

Run:  uvicorn api:app --reload --port 8000
Docs: http://localhost:8000/docs
"""

import json
import os
import tempfile
import uuid
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import UUID4, BaseModel, Field
from starlette.concurrency import run_in_threadpool
from seekai.api_guard import RequestGuard

from backend import (
    MAX_FILE_MB,
    SUPPORTED_EXTENSIONS,
    StorageUnavailable,
    answer_question,
    check_storage,
    close_storage,
    delete_session_documents,
    list_session_documents,
    start_retention_worker,
    upsert_documents,
)

@asynccontextmanager
async def lifespan(_: FastAPI):
    stopped, thread = start_retention_worker()
    try:
        yield
    finally:
        stopped.set()
        await run_in_threadpool(thread.join, 5)
        if not thread.is_alive():
            await run_in_threadpool(close_storage)


app = FastAPI(title="SeekAI API", version="2.0.0", lifespan=lifespan)
origins = os.getenv("SEEKAI_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
allowed_origins = tuple(origin.strip() for origin in origins.split(",") if origin.strip())
app.add_middleware(RequestGuard, api_key=os.getenv("SEEKAI_API_KEY", ""), upload_bytes=MAX_FILE_MB * 1024 * 1024,
                   allowed_origins=allowed_origins)
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins,
                   allow_methods=["GET", "POST", "DELETE"], allow_headers=["Content-Type", "X-API-Key"])


@app.exception_handler(StorageUnavailable)
def storage_error(_: Request, error: StorageUnavailable):
    return JSONResponse(status_code=503, content={"detail": str(error)})


class ChatTurn(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(max_length=4000)


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    history: Optional[list[ChatTurn]] = Field(default=None, max_length=20)


class SourceOut(BaseModel):
    file_name: str
    page: Optional[str]
    score: float
    text: str
    document_id: Optional[str] = None


class ClaimOut(BaseModel):
    text: str
    block: Optional[int]
    context_block: Optional[int] = None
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
    mode = check_storage()
    return {"status": "ok", "storage": mode, "pipeline": cfg.name, "retrieval": cfg.retrieval, "top_k": cfg.top_k,
            "similarity_cutoff": cfg.similarity_cutoff,
            "verify": cfg.verify and cfg.generation == "claims", "critic": cfg.critic}


@app.post("/sessions")
def create_session() -> dict:
    return {"session_id": str(uuid.uuid4())}


@app.post("/sessions/{session_id}/documents")
def upload_document(session_id: UUID4, file: UploadFile = File(...)) -> dict:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(415, f"Unsupported file type '{ext}'.")

    data = file.file.read(MAX_FILE_MB * 1024 * 1024 + 1)
    if len(data) > MAX_FILE_MB * 1024 * 1024:
        raise HTTPException(413, f"File exceeds {MAX_FILE_MB} MB.")

    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        tmp.write(data)
        path = tmp.name
    try:
        return upsert_documents(path, str(session_id), file_name=file.filename)
    except ValueError as e:
        raise HTTPException(422, str(e))
    finally:
        os.remove(path)


@app.get("/sessions/{session_id}/documents")
def get_documents(session_id: UUID4) -> dict:
    documents = list_session_documents(str(session_id))
    return {"files": sorted({d["file_name"] for d in documents}), "documents": documents}


@app.post("/sessions/{session_id}/query", response_model=QueryResponse)
def query(session_id: UUID4, req: QueryRequest) -> QueryResponse:
    history = [t.model_dump() for t in req.history] if req.history else None
    result = answer_question(req.question, str(session_id), history=history, stream=False)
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
def query_stream(session_id: UUID4, req: QueryRequest) -> StreamingResponse:
    """
    Streams the answer as NDJSON lines:
      {"type": "meta",  "standalone_question", "sources", "timings_ms",
                        "claims", "confidence", "route", "refusal_reason", "threshold"}
      {"type": "token", "text": "..."}            (repeated)
      {"type": "done",  "timings_ms": {...}}
    """
    history = [t.model_dump() for t in req.history] if req.history else None
    result = answer_question(req.question, str(session_id), history=history, stream=True)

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
                    data = json.load(f, parse_constant=lambda _: None)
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
        return json.load(f, parse_constant=lambda _: None)


@app.delete("/sessions/{session_id}")
def delete_session(session_id: UUID4) -> dict:
    delete_session_documents(str(session_id))
    return {"deleted": str(session_id)}
