# iOSDevAgent

一个面向 iOS 开发者的 **10 天手写 Agent 编排实战工程**。

**核心原则**：不引入 LangChain / CrewAI 等黑盒框架，全程只用 **Python + 官方 `openai` SDK（兼容任意 OpenAI 格式云端付费模型）+ Pydantic**，从最底层的单次调用与 ReAct 循环起步，逐步亲手实现工具护栏、路由、串行流水线、并行审查、反思自纠环与多 Agent 协作，最终打磨成一个日常 iOS 开发真能用上的 CLI 小助手。

## 10 天实战进度

- [x] **Day 1**：工程初始化、统一 LLM 封装、Token/费用统计、结构化 JSON 输出
- [ ] **Day 2**：手写单 Agent ReAct + Tool Calling 闭环（读本地目录与 Swift 文件）
- [ ] **Day 3**：接入 iOS 工具链（`git diff`、代码搜索、日志读取与上下文截断）
- [ ] **Day 4**：工具权限分级与高危操作人工确认（Human-in-the-Loop）
- [ ] **Day 5**：意图路由（Routing）+ 串行流水线（Prompt Chaining）
- [ ] **Day 6**：并行编排（Parallelization：并发安全 / SwiftUI 性能 / 规范三路并行审查）
- [ ] **Day 7**：反思自纠环（Evaluator-Optimizer：Swift 单测生成 → 评审 → 修正）
- [ ] **Day 8**：Planner + Worker 多步任务编排与共享状态
- [ ] **Day 9**：长期规则记忆（`rules.md`）+ 编排链路 Tracing 成本面板
- [ ] **Day 10**：最小化回归评测（Evals）与日常化收口

完整规划见 [docs/PLAN.md](docs/PLAN.md)。

## 快速开始（Day 1）

## 常用命令（通过 `justfile` 统一管理）

```bash
# 查看所有命令
just

# 安装依赖（自动建 .venv 并安装 openai / pydantic / rich / pytest / ruff）
just install

# 配置 API Key（支持 OpenAI 与 Gemini 等兼容接口）
cp .env.example .env

# 检查配置 / 测试对话 / 测试结构化分诊
just config
just ping "用一句话解释 Swift 的 actor 是干什么的"
just triage "首页 SwiftUI 列表滑动时偶发卡顿，且在异步刷新数据时控制台报主线程更新警告"

# 代码格式化、静态检查、自动修复、跑单测、一键全量检查
just fmt
just lint
just fix
just test
just check
```
