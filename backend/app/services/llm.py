from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from ..core.config import OPENAI_API_KEY, OPENAI_AUDIT_MODEL, OPENAI_BASE_URL, OPENAI_MODEL


class LLMUnavailableError(RuntimeError):
    pass


def _build_client() -> OpenAI:
    if not OPENAI_API_KEY:
        raise LLMUnavailableError("OPENAI_API_KEY is not configured.")
    kwargs: dict[str, Any] = {
        "api_key": OPENAI_API_KEY,
        "base_url": "https://api.openai.com/v1",
    }
    if OPENAI_BASE_URL and OPENAI_BASE_URL.strip():
        kwargs["base_url"] = OPENAI_BASE_URL.strip()
    return OpenAI(**kwargs)


def json_completion(system_prompt: str, user_prompt: str, *, audit: bool = False) -> dict[str, Any]:
    client = _build_client()
    model = OPENAI_AUDIT_MODEL if audit else OPENAI_MODEL
    response = client.responses.create(
        model=model,
        input=[
            {"role": "system", "content": [{"type": "input_text", "text": system_prompt}]},
            {"role": "user", "content": [{"type": "input_text", "text": user_prompt}]},
        ],
    )
    raw_text = response.output_text
    return json.loads(raw_text)
