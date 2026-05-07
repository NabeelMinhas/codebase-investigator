from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class Citation(BaseModel):
    file_path: str
    start_line: int
    end_line: int
    excerpt: Optional[str] = None


class Finding(BaseModel):
    claim: str
    reasoning: str
    citations: list[Citation] = Field(default_factory=list)
    confidence_type: Literal["supported", "inference", "speculative"] = "supported"


class SuggestedChange(BaseModel):
    change: str
    risk: str
    citations: list[Citation] = Field(default_factory=list)


class AnswerPayload(BaseModel):
    summary: str
    findings: list[Finding] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    suggested_changes: list[SuggestedChange] = Field(default_factory=list)


class ClaimReview(BaseModel):
    claim: str
    status: Literal["supported", "partially_supported", "unsupported", "contradicted"]
    notes: str


class CitationIssue(BaseModel):
    file_path: str
    start_line: int
    end_line: int
    issue: str


class CrossTurnConsistency(BaseModel):
    status: Literal["consistent", "inconsistent"]
    notes: str


class AuditPayload(BaseModel):
    verdict: Literal["pass", "caution", "fail"]
    summary: str
    claim_reviews: list[ClaimReview] = Field(default_factory=list)
    citation_issues: list[CitationIssue] = Field(default_factory=list)
    cross_turn_consistency: CrossTurnConsistency
    risk_notes: list[str] = Field(default_factory=list)


class RepoSession(BaseModel):
    id: str
    repo_url: str
    repo_name: str
    local_path: str
    commit_sha: str
    default_branch: Optional[str] = None
    created_at: datetime


class TurnRecord(BaseModel):
    id: str
    session_id: str
    question: str
    answer: AnswerPayload
    audit: AuditPayload
    retrieval: list[dict]
    created_at: datetime


class ClaimRecord(BaseModel):
    id: str
    session_id: str
    turn_id: str
    claim_text: str
    support_status: str
    citations: list[Citation]
    supersedes_claim_id: Optional[str] = None
    created_at: datetime
