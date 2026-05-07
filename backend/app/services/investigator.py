from __future__ import annotations

import json

from ..models import AnswerPayload, Citation, Finding, SuggestedChange
from .llm import LLMUnavailableError, json_completion


SYSTEM_PROMPT = """You are a codebase investigator.
Return strict JSON with keys: summary, findings, open_questions, suggested_changes.
Rules:
- Ground every substantive claim in citations.
- Use only the provided repository context and prior claims.
- If evidence is incomplete, say so in confidence_type.
- findings is an array of objects: claim, reasoning, citations, confidence_type.
- suggested_changes is an array of objects: change, risk, citations.
- citations objects use: file_path, start_line, end_line, excerpt.
- Do not wrap the JSON in markdown.
"""


def build_answer(question: str, retrieved_chunks: list[dict], prior_claims: list[dict]) -> AnswerPayload:
    if not retrieved_chunks:
        return AnswerPayload(
            summary="I could not find relevant code for that question in the indexed repository.",
            open_questions=["Try naming a file, symbol, or workflow to narrow the search."],
            findings=[],
            suggested_changes=[],
        )

    try:
        payload = json_completion(
            SYSTEM_PROMPT,
            user_prompt=_build_user_prompt(question, retrieved_chunks, prior_claims),
        )
        return AnswerPayload.model_validate(payload)
    except (LLMUnavailableError, json.JSONDecodeError, ValueError):
        return _fallback_answer(question, retrieved_chunks)


def _build_user_prompt(question: str, retrieved_chunks: list[dict], prior_claims: list[dict]) -> str:
    return json.dumps(
        {
            "question": question,
            "prior_claims": prior_claims,
            "repository_context": retrieved_chunks,
        },
        ensure_ascii=True,
    )


def _fallback_answer(question: str, retrieved_chunks: list[dict]) -> AnswerPayload:
    top_chunks = retrieved_chunks[:3]
    findings = [
        Finding(
            claim=f"Relevant code appears in {chunk['file_path']}.",
            reasoning="This chunk ranked highest for the question based on path and content overlap.",
            citations=[
                Citation(
                    file_path=chunk["file_path"],
                    start_line=chunk["start_line"],
                    end_line=chunk["end_line"],
                    excerpt=chunk["content"][:500],
                )
            ],
            confidence_type="inference",
        )
        for chunk in top_chunks
    ]
    return AnswerPayload(
        summary=(
            "Model-backed answer generation is not configured, so this is a retrieval-first fallback. "
            "Review the cited files below before trusting any conclusion."
        ),
        findings=findings,
        open_questions=[f"Question asked: {question}"],
        suggested_changes=[
            SuggestedChange(
                change="Configure OPENAI_API_KEY to enable grounded narrative answers and audits.",
                risk="Without a model-backed pass, the system can only surface likely evidence, not evaluate it.",
                citations=[],
            )
        ],
    )

