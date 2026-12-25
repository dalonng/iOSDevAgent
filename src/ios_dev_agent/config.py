"""Configuration loader for iOSDevAgent."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

PLACEHOLDER_KEY = "sk-replace-with-your-key"


class ConfigError(RuntimeError):
    """Raised when required environment variables are missing or invalid."""


@dataclass(frozen=True)
class Settings:
    api_key: str
    base_url: str | None
    model: str
    fast_model: str
    price_input_per_1m: float
    price_output_per_1m: float

    @property
    def masked_api_key(self) -> str:
        if len(self.api_key) <= 8:
            return "*" * len(self.api_key)
        return f"{self.api_key[:6]}...{self.api_key[-4:]}"


def _parse_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ConfigError(f"环境变量 {name}={raw!r} 不是合法的数字") from exc


def load_settings(*, require_api_key: bool = True) -> Settings:
    """Load settings from .env and process environment."""
    load_dotenv()

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if require_api_key and (not api_key or api_key == PLACEHOLDER_KEY):
        raise ConfigError(
            "未检测到有效的 OPENAI_API_KEY。\n"
            "请先执行: cp .env.example .env，然后在 .env 中填入你的真实 API Key。"
        )

    base_url = os.getenv("OPENAI_BASE_URL", "").strip() or None
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
    fast_model = os.getenv("OPENAI_FAST_MODEL", "").strip() or model

    return Settings(
        api_key=api_key,
        base_url=base_url,
        model=model,
        fast_model=fast_model,
        price_input_per_1m=_parse_float("PRICE_INPUT_PER_1M", 0.15),
        price_output_per_1m=_parse_float("PRICE_OUTPUT_PER_1M", 0.60),
    )
