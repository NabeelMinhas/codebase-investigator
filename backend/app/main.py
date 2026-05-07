from __future__ import annotations

import subprocess
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .core.config import DEFAULT_TOP_K
from .core.db import initialize_database
from .models import TurnRecord
from .schemas import (
    AskQuestionRequest,
    AskQuestionResponse,
    CreateSessionRequest,
    SessionDetailResponse,
    SessionResponse,
)
from .services.auditor import build_audit
from .services.investigator import build_answer
from .services.repo_loader import chunk_repository, clone_repository, read_index, write_index
from .services.retriever import hybrid_retrieve
from .services.store import (
    get_session,
    insert_claims,
    insert_session,
    insert_turn,
    list_claims,
    list_turns,
)

app = FastAPI(title="Codebase Investigator API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    initialize_database()


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


@app.post("/api/sessions", response_model=SessionResponse)
def create_session(payload: CreateSessionRequest) -> SessionResponse:
    try:
        session = clone_repository(str(payload.repo_url))
        chunks = chunk_repository(session.local_path)
        write_index(session.local_path, chunks)
        insert_session(session)
        return SessionResponse(session=session, indexed_files=len({chunk["file_path"] for chunk in chunks}), chunk_count=len(chunks))
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.strip() or exc.stdout.strip() or "Failed to clone repository."
        raise HTTPException(status_code=400, detail=detail) from exc


@app.get("/api/sessions/{session_id}", response_model=SessionDetailResponse)
def get_session_detail(session_id: str) -> SessionDetailResponse:
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return SessionDetailResponse(
        session=session,
        turns=list_turns(session_id),
        claims=list_claims(session_id),
    )


@app.post("/api/sessions/{session_id}/questions", response_model=AskQuestionResponse)
def ask_question(session_id: str, payload: AskQuestionRequest) -> AskQuestionResponse:
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    chunks = read_index(session.local_path)
    prior_claims = [claim.model_dump() for claim in list_claims(session_id)]
    retrieved = hybrid_retrieve(payload.question, chunks, DEFAULT_TOP_K)
    answer = build_answer(payload.question, retrieved, prior_claims)
    audit = build_audit(answer.model_dump(), retrieved, prior_claims)

    turn = TurnRecord(
        id=str(uuid.uuid4()),
        session_id=session_id,
        question=payload.question,
        answer=answer,
        audit=audit,
        retrieval=retrieved,
        created_at=datetime.now(timezone.utc),
    )
    insert_turn(turn)
    tracked_claims = insert_claims(session_id, turn.id, turn.answer.model_dump()["findings"])
    return AskQuestionResponse(turn=turn, tracked_claims=tracked_claims)
