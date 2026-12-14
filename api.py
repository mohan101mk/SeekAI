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


app = FastAPI(title="SeekAI API", version="1.0.0", lifespan=lifespan)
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


class QueryResponse(BaseModel):
    answer: str
    standalone_question: Optional[str]
    sources: list[SourceOut]
    timings_ms: dict


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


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
    )


@app.post("/sessions/{session_id}/query/stream")
def query_stream(session_id: str, req: QueryRequest) -> StreamingResponse:
    """
    Streams the answer as NDJSON lines:
      {"type": "meta",  "standalone_question", "sources", "timings_ms"}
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
        }
        yield json.dumps(meta) + "\n"
        tokens = [result.answer] if isinstance(result.answer, str) else result.answer
        for token in tokens:
            yield json.dumps({"type": "token", "text": token}) + "\n"
        yield json.dumps({"type": "done", "timings_ms": result.timings_ms}) + "\n"

    return StreamingResponse(events(), media_type="application/x-ndjson")


@app.delete("/sessions/{session_id}")
def delete_session(session_id: str) -> dict:
    delete_session_documents(session_id)
    return {"deleted": session_id}
