# iOSDevAgent：10 天手写 Agent 编排实战方案

> **核心原则**：不引入 LangChain / CrewAI 等黑盒框架，全程使用 **Python + 官方 `openai` SDK（兼容 OpenAI / DeepSeek / OpenRouter / 火山方舟等云端付费模型）**，用完全透明的代码把 Agent 编排的每一层机制亲手写透，并产出一个日常 iOS 开发真能用上的命令行助手。

## 一、核心编排架构演进图

```mermaid
flowchart TD
    User["iOS 开发者指令 (CLI)"] --> Router["意图路由器 Router (轻量便宜模型)"]
    Router -->|日志排错| Loop["单 Agent ReAct 循环 (工具调用 + 安全护栏)"]
    Router -->|代码审查| Par["并行编排 Parallelization"]
    Router -->|生成单测| EvalLoop["反思自纠环 Evaluator-Optimizer"]

    subgraph ParallelReview["并行专项审查 (Fan-out)"]
        P1["内存与并发安全审查"]
        P2["SwiftUI 与性能审查"]
        P3["代码规范审查"]
    end

    Par --> P1
    Par --> P2
    Par --> P3
    P1 --> Agg["汇总去重节点 Aggregator"]
    P2 --> Agg
    P3 --> Agg

    Loop --> Tools["本地工具层 (git diff / 读文件 / 跑测试)"]
    EvalLoop --> Tools
    Agg --> Trace["可观测日志与 Token 成本统计"]
    Loop --> Trace
    EvalLoop --> Trace
```

## 二、10 天开发路线（每天 1–2 小时）

### 第一阶段：打穿单 Agent 底层循环（Day 1–2）

- **Day 1**：初始化工程与虚拟环境；封装 `llm.py`（统一调用、Token 与费用统计）；跑通基于 Pydantic 的结构化 JSON 输出。
- **Day 2**：在 `tools.py` 写只读工具 `list_dir` / `read_file`；在 `agent_loop.py` 手写 `while step < MAX_STEPS` 的 ReAct + Tool Calling 循环。

### 第二阶段：接入真实 iOS 工具与工程护栏（Day 3–4）

- **Day 3**：接入 `get_git_diff`、`search_code`、`run_swift_test`（或读取编译/测试报错日志），加入大输出截断防止上下文爆炸。
- **Day 4**：实现工具权限分级（`READ_ONLY` vs `NEEDS_APPROVAL`），写入类操作强制终端人工确认 `[y/N]`，并处理工具报错回传自纠。

### 第三阶段：掌握 Agent 编排四大核心模式（Day 5–7）

- **Day 5**：**Routing（意图路由）+ Prompt Chaining（串行流水线）**——用低价模型做任务分类，再走确定性多步流水线。
- **Day 6**：**Parallelization（并行扇出与汇总）**——用 `asyncio.gather` 同时跑 3 个专项审查视角，再由 Aggregator 合并去重。
- **Day 7**：**Evaluator-Optimizer（反思自纠环）**——生成 Swift 单元测试草稿 → 评审打分提意见 → 带着反馈重写（最多 3 轮）。

### 第四阶段：多 Agent 协作、记忆与可观测性（Day 8–9）

- **Day 8**：**Planner + Worker 多步编排**——将大任务拆成有序子任务清单，通过共享 `ExecutionState` 推进。
- **Day 9**：**长期记忆 + Tracing 成本面板**——加载项目级 `rules.md` 规范；打印整条编排链路的节点树、耗时、Token 与费用。

### 第五阶段：最小化评测与收口（Day 10）

- **Day 10**：准备 5–8 个真实 iOS 案例对比「单 Prompt 直接问」vs「编排工作流」的质量与成本；打包为本机随时可用的 `ios-agent` 命令。
