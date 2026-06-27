# Agent 包（agent/）

**独立 Agent 应用包**：LangGraph 多步推理 + 工具调用。

知识库检索**只**走 `rag_toolkit.client`，不加载向量/检索实现。

## 目录

```
agent/
├── main.py                 FastAPI 入口 :8000
├── config/settings.py      LLM、Redis、MySQL、RAG_API_BASE_URL
├── core/                   日志、异常
├── api/
│   ├── agent_routes.py     POST /api/agent/chat
│   └── routes.py           GET /api/health
├── services/
│   ├── agent_service.py    编排 workflow + 持久化
│   └── redis_service.py    会话状态
├── agents/
│   ├── rag_agent.py        LLM + 系统提示
│   └── workflow.py         LangGraph 图
├── tools/
│   ├── retrieval_tool.py   → rag_toolkit.client
│   ├── file_tool.py
│   └── database_tool.py
├── database/               MySQL（Agent 聊天记录）
└── models/chat_model.py
```

## 启动

```bash
python main.py
# 或
python -m agent.main
```

需先启动 RAG 服务，并设置 `RAG_API_BASE_URL=http://127.0.0.1:8001`。
