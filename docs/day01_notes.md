# Day 1 笔记：为什么编排的第一步是“结构化输出”和“成本观测”？

## 1. 为什么不用 LangChain 等框架？

初学者直接上框架，很容易只记住 API 名字，却看不清底层到底发生了几次模型请求、每次传了多少 Token、为什么会卡死循环。

实际上，所有云端大模型对话接口的核心协议都极简：

1. 输入一个 `messages` 数组（`system` / `user` / `assistant` / `tool`）。
2. 模型返回一段文本，或者一组 `tool_calls` 请求。
3. 接口附带 `usage`（`prompt_tokens` / `completion_tokens`）。

用官方 `openai` SDK 自己写一层 100 行以内的 `LLMClient`，后面写路由、并行、反思环时，每一行数据流都尽在掌握。

## 2. 为什么 Day 1 就实现 `chat_json()`（结构化输出）？

Agent **编排**的本质，是让**代码逻辑控制大模型的流转**（比如：`if route.category == "debug": ...`）。

如果模型返回的是自由发挥的自然语言，你的 Python 代码就没法可靠地做分支判断、并行汇总或状态更新。通过：

- 把 Pydantic 模型的 `JSON Schema` 放进系统提示词；
- 打开 `response_format={"type": "json_object"}`；
- 拿到字符串后用 `schema.model_validate_json(...)` 强校验；

这套做法既能保证拿到强类型 Python 对象，又能**兼容 OpenAI、DeepSeek、OpenRouter、火山方舟等几乎所有 OpenAI 兼容服务商**（不会因为某些厂商暂不支持 strict `json_schema` 报错）。

## 3. 为什么从第一天就统计 Token 与费用？

等你到了 Day 6（并行 3 路审查）和 Day 7（反思重试 3 轮）时，一次命令背后会触发 4–6 次模型调用。从 Day 1 就把每次调用的 `UsageRecord`（耗时 + 输入/输出 Token + 估算费用）结构化记录下来，后面扩展成全链路 Tracing 面板就水到渠成。
