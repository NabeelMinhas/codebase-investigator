from __future__ import annotations

import json

from ..models import AuditPayload, CitationIssue, ClaimReview, CrossTurnConsistency
from .llm import LLMUnavailableError, json_completion


SYSTEM_PROMPT = """You are an independent audit reviewer for code investigation answers.
Return strict JSON with keys: verdict, summary, claim_reviews, citation_issues, cross_turn_consistency, risk_notes.
Rules:
- You are reviewing someone else's answer, not restating it.
- Verify whether each claim is supported by the cited lines.
- Flag missing evidence, contradictions, and risky change suggestions.
- claim_reviews objects: claim, status, notes.
- citation_issues objects: file_path, start_line, end_line, issue.
- cross_turn_consistency object: status, notes.
- Do not wrap the JSON in markdown.
"""


def build_audit(answer_payload: dict, retrieved_chunks: list[dict], prior_claims: list[dict]) -> AuditPayload:
    try:
        payload = json_completion(
            SYSTEM_PROMPT,
            user_prompt=json.dumps(
                {
                    "answer": answer_payload,
                    "repository_context": retrieved_chunks,
                    "prior_claims": prior_claims,
                },
                ensure_ascii=True,
            ),
            audit=True,
        )
        return AuditPayload.model_validate(payload)
    except (LLMUnavailableError, json.JSONDecodeError, ValueError):
        claim_reviews = [
            ClaimReview(
                claim=finding["claim"],
                status="partially_supported" if finding.get("citations") else "unsupported",
                notes=(
                    "Fallback audit: citation presence was checked, but no independent model review was available."
                ),
            )
            for finding in answer_payload.get("findings", [])
        ]
        citation_issues = [
            CitationIssue(
                file_path=finding["citations"][0]["file_path"],
                start_line=finding["citations"][0]["start_line"],
                end_line=finding["citations"][0]["end_line"],
                issue="Citation was not independently validated by a separate model.",
            )
            for finding in answer_payload.get("findings", [])
            if finding.get("citations")
        ]
        return AuditPayload(
            verdict="caution",
            summary="Independent audit model is not configured. This fallback only checks that citations exist.",
            claim_reviews=claim_reviews,
            citation_issues=citation_issues,
            cross_turn_consistency=CrossTurnConsistency(
                status="consistent",
                notes="No contradiction analysis was performed in fallback mode.",
            ),
            risk_notes=[
                "Configure OPENAI_API_KEY and a separate audit model for a real independent review.",
            ],
        )

