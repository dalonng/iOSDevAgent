"""Command-line entry point for iOSDevAgent (Day 1)."""

from __future__ import annotations

import argparse
import sys
from typing import Literal

from pydantic import BaseModel, Field
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from ios_dev_agent.config import ConfigError, load_settings
from ios_dev_agent.llm import LLMClient, StructuredOutputError, UsageRecord

console = Console()


class TaskTriage(BaseModel):
    """Structured triage output — the building block for Day 5 routing & orchestration."""

    category: Literal[
        "bug_fix", "performance", "code_review", "architecture", "testing", "other"
    ] = Field(description="最匹配的 iOS 开发任务类别")
    summary: str = Field(description="一句话概括核心问题")
    suspected_areas: list[str] = Field(
        description="可能涉及的 iOS 技术模块（如 SwiftUI、Swift Concurrency、Combine、CoreData 等）"
    )
    suggested_next_steps: list[str] = Field(description="建议按顺序执行的 2-4 个排查或开发步骤")
    complexity: Literal["low", "medium", "high"] = Field(description="预估复杂度")


def _print_usage(usage: UsageRecord) -> None:
    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Model")
    table.add_column("Input Tokens", justify="right")
    table.add_column("Output Tokens", justify="right")
    table.add_column("Total", justify="right")
    table.add_column("Latency", justify="right")
    table.add_column("Est. Cost (USD)", justify="right")
    table.add_row(
        usage.model,
        str(usage.input_tokens),
        str(usage.output_tokens),
        str(usage.total_tokens),
        f"{usage.latency_ms} ms",
        f"${usage.estimated_cost_usd:.6f}",
    )
    console.print(table)


def cmd_check_config() -> int:
    settings = load_settings(require_api_key=False)
    table = Table(title="iOSDevAgent Configuration", show_header=True)
    table.add_column("Item", style="bold")
    table.add_column("Value")
    masked_key = settings.masked_api_key if settings.api_key else "[red]未配置[/red]"
    table.add_row("OPENAI_API_KEY", masked_key)
    table.add_row("OPENAI_BASE_URL", settings.base_url or "https://api.openai.com/v1 (default)")
    table.add_row("OPENAI_MODEL", settings.model)
    table.add_row("OPENAI_FAST_MODEL", settings.fast_model)
    table.add_row(
        "Price Est. (per 1M)",
        f"in=${settings.price_input_per_1m} / out=${settings.price_output_per_1m}",
    )
    console.print(table)
    return 0


def cmd_ping(prompt: str, model: str | None) -> int:
    settings = load_settings(require_api_key=True)
    client = LLMClient(settings)
    result = client.chat(
        [
            {
                "role": "system",
                "content": "你是一位经验丰富的资深 iOS 工程师，回答简洁、准确、切中要点。",
            },
            {"role": "user", "content": prompt},
        ],
        model=model,
    )
    console.print(Panel(result.content, title="LLM Reply", border_style="green"))
    _print_usage(result.usage)
    return 0


def cmd_analyze_task(description: str, model: str | None) -> int:
    settings = load_settings(require_api_key=True)
    client = LLMClient(settings)
    triage, usage = client.chat_json(
        [
            {
                "role": "system",
                "content": "你是 iOS 研发分诊助手，把开发需求或报错拆解为结构化 JSON。",
            },
            {"role": "user", "content": description},
        ],
        schema=TaskTriage,
        model=model,
    )

    body = (
        f"[bold]类别：[/bold]{triage.category}  |  [bold]复杂度：[/bold]{triage.complexity}\n"
        f"[bold]摘要：[/bold]{triage.summary}\n\n"
        f"[bold]可能涉及领域：[/bold]{', '.join(triage.suspected_areas)}\n\n"
        "[bold]建议下一步：[/bold]\n"
        + "\n".join(f"  {idx}. {step}" for idx, step in enumerate(triage.suggested_next_steps, 1))
    )
    console.print(Panel(body, title="Structured Output (TaskTriage)", border_style="blue"))
    _print_usage(usage)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ios-agent",
        description="iOSDevAgent — 从零手写 Agent 编排实战 CLI（Day 1）",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("check-config", help="检查本地 .env 配置（不泄露明文 Key）")

    p_ping = sub.add_parser("ping", help="单次模型对话 + Token/耗时/费用观测")
    p_ping.add_argument("prompt", help="要发送给模型的问题")
    p_ping.add_argument("--model", default=None, help="临时覆盖默认模型名")

    p_triage = sub.add_parser("analyze-task", help="结构化 JSON 输出演示：分诊一条 iOS 开发任务")
    p_triage.add_argument("description", help="自然语言描述的 iOS 需求、报错或性能问题")
    p_triage.add_argument("--model", default=None, help="临时覆盖默认模型名")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "check-config":
            return cmd_check_config()
        if args.command == "ping":
            return cmd_ping(args.prompt, args.model)
        if args.command == "analyze-task":
            return cmd_analyze_task(args.description, args.model)
    except (ConfigError, StructuredOutputError) as exc:
        console.print(Panel(str(exc), title="Error", border_style="red"))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
