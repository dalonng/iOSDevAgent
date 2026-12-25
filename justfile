set dotenv-load := false

venv := ".venv/bin"

# 默认列出所有可用命令
default:
    @just --list

# 创建虚拟环境并安装全部开发依赖
install:
    test -d .venv || python3 -m venv .venv
    {{venv}}/pip install -e ".[dev]"

# 代码格式化 (Ruff format)
fmt:
    {{venv}}/ruff format src tests

# 检查格式是否规范（不修改文件，适合 CI）
fmt-check:
    {{venv}}/ruff format --check src tests

# 静态代码检查 (Ruff lint)
lint:
    {{venv}}/ruff check src tests

# 自动修复 lint 问题并格式化
fix:
    {{venv}}/ruff check --fix src tests
    {{venv}}/ruff format src tests

# 运行单元测试
test:
    {{venv}}/pytest -v

# 一键全量检查：lint + 格式校验 + 单元测试
check: lint fmt-check test

# 检查 .env 模型配置（不泄露明文 Key）
config:
    {{venv}}/ios-agent check-config

# Day 1：测试单次对话 + Token/耗时/费用统计
ping prompt="用一句话解释 Swift 的 actor 是干什么的":
    {{venv}}/ios-agent ping "{{prompt}}"

# Day 1：测试结构化 JSON 任务分诊
triage desc="首页 SwiftUI 列表滑动时偶发卡顿，且在异步刷新数据时控制台报主线程更新警告":
    {{venv}}/ios-agent analyze-task "{{desc}}"
