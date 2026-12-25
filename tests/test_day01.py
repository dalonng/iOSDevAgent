"""Unit tests for Day 1: config, LLMClient, token cost calculation, and structured JSON output."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from ios_dev_agent.cli import TaskTriage
from ios_dev_agent.config import Settings
from ios_dev_agent.llm import LLMClient, StructuredOutputError, strip_json_fences


class _FakeCompletions:
    def __init__(
        self,
        reply_text: str,
        prompt_tokens: int = 1000,
        completion_tokens: int = 500,
    ) -> None:
        self.reply_text = reply_text
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.last_kwargs: dict | None = None

    def create(self, **kwargs):
        self.last_kwargs = kwargs
        return SimpleNamespace(
            model=kwargs["model"],
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=self.reply_text),
                    finish_reason="stop",
                )
            ],
            usage=SimpleNamespace(
                prompt_tokens=self.prompt_tokens,
                completion_tokens=self.completion_tokens,
            ),
        )


def _make_fake_client(reply_text: str, prompt_tokens: int = 1000, completion_tokens: int = 500):
    completions = _FakeCompletions(reply_text, prompt_tokens, completion_tokens)
    fake_sdk = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    settings = Settings(
        api_key="sk-test-1234567890",
        base_url=None,
        model="gpt-4o-mini",
        fast_model="gpt-4o-mini",
        price_input_per_1m=0.15,
        price_output_per_1m=0.60,
    )
    return LLMClient(settings, client=fake_sdk), completions


def test_chat_returns_content_and_cost() -> None:
    client, completions = _make_fake_client(
        "actor 保护可变状态避免数据竞争",
        prompt_tokens=2000,
        completion_tokens=1000,
    )

    result = client.chat([{"role": "user", "content": "解释 actor"}])

    assert result.content == "actor 保护可变状态避免数据竞争"
    assert result.usage.input_tokens == 2000
    assert result.usage.output_tokens == 1000
    assert result.usage.total_tokens == 3000
    # 2000/1e6 * 0.15 + 1000/1e6 * 0.60 = 0.0003 + 0.0006 = 0.0009
    assert result.usage.estimated_cost_usd == pytest.approx(0.0009)
    assert completions.last_kwargs is not None
    assert completions.last_kwargs["model"] == "gpt-4o-mini"


def test_chat_json_parses_pydantic_model_with_fences() -> None:
    raw = """```json
    {
      "category": "performance",
      "summary": "SwiftUI 列表滑动卡顿且存在后台线程更新 UI",
      "suspected_areas": ["SwiftUI", "Swift Concurrency", "MainActor"],
      "suggested_next_steps": [
        "用 Instruments Time Profiler 定位主线程耗时",
        "为 ViewModel 标注 @MainActor"
      ],
      "complexity": "medium"
    }
    ```"""
    client, completions = _make_fake_client(raw)

    triage, usage = client.chat_json(
        [{"role": "user", "content": "列表卡顿且有主线程警告"}],
        schema=TaskTriage,
    )

    assert triage.category == "performance"
    assert triage.complexity == "medium"
    assert "MainActor" in triage.suspected_areas
    assert usage.total_tokens == 1500
    assert completions.last_kwargs is not None
    assert completions.last_kwargs["response_format"] == {"type": "json_object"}


def test_chat_json_raises_clear_error_on_schema_mismatch() -> None:
    client, _ = _make_fake_client('{"category": "invalid_cat"}')

    with pytest.raises(StructuredOutputError):
        client.chat_json([{"role": "user", "content": "test"}], schema=TaskTriage)


def test_strip_json_fences() -> None:
    assert strip_json_fences('```json\n{"a": 1}\n```') == '{"a": 1}'
    assert strip_json_fences('  {"a": 1}  ') == '{"a": 1}'
