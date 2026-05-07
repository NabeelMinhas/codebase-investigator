from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from ..core.db import decode_json, encode_json, get_connection, row_to_dict
from ..models import ClaimRecord, RepoSession, TurnRecord


def insert_session(session: RepoSession) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO sessions (id, repo_url, repo_name, local_path, commit_sha, default_branch, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session.id,
                session.repo_url,
                session.repo_name,
                session.local_path,
                session.commit_sha,
                session.default_branch,
                session.created_at.isoformat(),
            ),
        )
        conn.commit()


def get_session(session_id: str) -> Optional[RepoSession]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    data = row_to_dict(row)
    if not data:
        return None
    data["created_at"] = datetime.fromisoformat(data["created_at"])
    return RepoSession.model_validate(data)


def insert_turn(turn: TurnRecord) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO turns (id, session_id, question, answer_json, audit_json, retrieval_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                turn.id,
                turn.session_id,
                turn.question,
                encode_json(turn.answer.model_dump()),
                encode_json(turn.audit.model_dump()),
                encode_json(turn.retrieval),
                turn.created_at.isoformat(),
            ),
        )
        conn.commit()


def list_turns(session_id: str) -> list[TurnRecord]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM turns WHERE session_id = ? ORDER BY created_at ASC", (session_id,)
        ).fetchall()
    turns: list[TurnRecord] = []
    for row in rows:
        data = row_to_dict(row)
        if not data:
            continue
        data["answer"] = decode_json(data.pop("answer_json"))
        data["audit"] = decode_json(data.pop("audit_json"))
        data["retrieval"] = decode_json(data.pop("retrieval_json"))
        data["created_at"] = datetime.fromisoformat(data["created_at"])
        turns.append(TurnRecord.model_validate(data))
    return turns


def insert_claims(session_id: str, turn_id: str, findings: list[dict]) -> list[ClaimRecord]:
    timestamp = datetime.now(timezone.utc)
    claims: list[ClaimRecord] = []
    with get_connection() as conn:
        for finding in findings:
            claim = ClaimRecord(
                id=str(uuid.uuid4()),
                session_id=session_id,
                turn_id=turn_id,
                claim_text=finding["claim"],
                support_status=finding["confidence_type"],
                citations=finding.get("citations", []),
                created_at=timestamp,
            )
            conn.execute(
                """
                INSERT INTO claims (id, session_id, turn_id, claim_text, support_status, citations_json, supersedes_claim_id, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    claim.id,
                    claim.session_id,
                    claim.turn_id,
                    claim.claim_text,
                    claim.support_status,
                    encode_json([citation.model_dump() for citation in claim.citations]),
                    claim.supersedes_claim_id,
                    claim.created_at.isoformat(),
                ),
            )
            claims.append(claim)
        conn.commit()
    return claims


def list_claims(session_id: str) -> list[ClaimRecord]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM claims WHERE session_id = ? ORDER BY created_at ASC", (session_id,)
        ).fetchall()
    claims: list[ClaimRecord] = []
    for row in rows:
        data = row_to_dict(row)
        if not data:
            continue
        data["citations"] = decode_json(data.pop("citations_json"))
        data["created_at"] = datetime.fromisoformat(data["created_at"])
        claims.append(ClaimRecord.model_validate(data))
    return claims
