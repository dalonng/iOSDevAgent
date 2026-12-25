"""Thin OpenAI-compatible LLM wrapper with token accounting and structured JSON output.

Day 1 core idea:
- Keep every request transparent (no framework magic).
- Track latency, tokens, and estimated USD cost from day one.
- Enforce typed JSON outputs via Pydantic so orchestration code can branch reliably.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any, TypeVar

from openai import OpenAI
from pydantic import BaseModel, ValidationError

from ios_dev_agent.config import Settings

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class StructuredOutputError(RuntimeError):
    """Raised when the model output cannot be validated against the target Pydantic schema."""


@dataclass(frozen=True)
class UsageRecord:
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    estimated_cost_usd: float

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


@dataclass(frozen=True)
class LLMResult:
    content: str
    usage: UsageRecord
    finish_reason: str | None = None


def strip_json_fences(text: str) -> str:
    """Remove optional ```json ... ``` wrappers returned by some OpenAI-compatible APIs."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


class LLMClient:
    """Minimal wrapper around the official OpenAI Python SDK."""

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self.settings = settings
        self._client = client or OpenAI(
            api_key=settings.api_key,
            base_url=settings.base_url,
        )

    def _estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        in_cost = (input_tokens / 1_000_000) * self.settings.price_input_per_1m
        out_cost = (output_tokens / 1_000_000) * self.settings.price_output_per_1m
        return round(in_cost + out_cost, 6)

    def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        temperature: float = 0.2,
        response_format: dict[str, Any] | None = None,
    ) -> LLMResult:
        """Execute a single chat completion call and record latency & token usage."""
        target_model = model or self.settings.model
        kwargs: dict[str, Any] = {
            "model": target_model,
            "messages": messages,
            "temperature": temperature,
        }
        if response_format is not None:
            kwargs["response_format"] = response_format

        started = time.perf_counter()
        response = self._client.chat.completions.create(**kwargs)
        latency_ms = int((time.perf_counter() - started) * 1000)

        choice = response.choices[0]
        content = choice.message.content or ""
        raw_usage = getattr(response, "usage", None)
        input_tokens = getattr(raw_usage, "prompt_tokens", 0) or 0
        output_tokens = getattr(raw_usage, "completion_tokens", 0) or 0

        usage = UsageRecord(
            model=getattr(response, "model", None) or target_model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            estimated_cost_usd=self._estimate_cost(input_tokens, output_tokens),
        )
        return LLMResult(
            content=content,
            usage=usage,
            finish_reason=getattr(choice, "finish_reason", None),
        )

    def chat_json(
        self,
        messages: list[dict[str, Any]],
        schema: type[SchemaT],
        *,
        model: str | None = None,
        temperature: float = 0.0,
    ) -> tuple[SchemaT, UsageRecord]:
        """Request a JSON response and validate it into a typed Pydantic model.

        Uses `json_object` mode + embedded JSON Schema instructions rather than strict
        `json_schema` so it stays portable across OpenAI, DeepSeek, OpenRouter, and Ark.
        """
        schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=False, indent=2)
        schema_instruction = (
            "你必须且只能输出一个合法的 JSON 对象（不要输出任何额外说明或 Markdown 文本），"
            f"并严格遵循以下 JSON Schema：\n{schema_json}"
        )
        augmented_messages = [
            {"role": "system", "content": schema_instruction},
            *messages,
        ]

        result = self.chat(
            augmented_messages,
            model=model,
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        raw_json = strip_json_fences(result.content)
        try:
            parsed = schema.model_validate_json(raw_json)
        except ValidationError as exc:
            raise StructuredOutputError(
                f"模型输出未能通过 {schema.__name__} 校验。\n"
                f"原始输出：{result.content}\n"
                f"校验错误：{exc}"
            ) from exc

        return parsed, result.usage
