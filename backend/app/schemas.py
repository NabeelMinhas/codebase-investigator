from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, HttpUrl

from .models import AuditPayload, AnswerPayload, ClaimRecord, RepoSession, TurnRecord


class CreateSessionRequest(BaseModel):
    repo_url: HttpUrl


class SessionResponse(BaseModel):
    session: RepoSession
    indexed_files: int
    chunk_count: int


class AskQuestionRequest(BaseModel):
    question: str


class AskQuestionResponse(BaseModel):
    turn: TurnRecord
    tracked_claims: list[ClaimRecord]


class SessionDetailResponse(BaseModel):
    session: RepoSession
    turns: list[TurnRecord]
    claims: list[ClaimRecord]

