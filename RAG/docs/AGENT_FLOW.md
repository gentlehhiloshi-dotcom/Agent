# Agent 流程说明

本文档描述 LangGraph Agent 模块的执行流程、状态管理与工具调用策略。

## 架构概览

```
用户问题 (POST /api/agent/chat)
        │
        ▼
  AgentService.chat()
        │
        ├─ Redis 加载会话历史
        │
        ▼
  LangGraph Workflow (agents/workflow.py)
        │
        ├─ agent 节点：LLM + OpenAI Function Calling 判断是否调用工具
        │
        ├─ tools 节点：knowledge_retrieval / read_file / database_query
        │       └─ knowledge_retrieval → HTTP POST /api/retrieve
        │
        ├─ track_tools 节点：记录 tools_used
        │
        └─ 循环直至 LLM 给出最终回答
        │
        ▼
  持久化 Redis 状态 + MySQL chat_messages
        │
        ▼
  返回 { answer, tools_used, session_id }
```

## LangGraph 状态图

```mermaid
flowchart LR
    START --> agent
    agent -->|有 tool_calls| tools
    agent -->|无 tool_calls| END
    tools --> track_tools
    track_tools --> agent
```

## 工具说明

| 工具 | 文件 | 用途 |
|------|------|------|
| `knowledge_retrieval_tool` | `tools/retrieval_tool.py` | **HTTP** 调用 `POST /api/retrieve` 检索知识库 |
| `read_file_tool` | `tools/file_tool.py` | 读取 `uploads/` 目录文本文件 |
| `database_query_tool` | `tools/database_tool.py` | 只读 SELECT 查询 MySQL |

## API

### POST `/api/agent/chat`

**Request**

```json
{
  "question": "企业知识库里关于 RAG 的内容是什么？",
  "session_id": "optional-session-id",
  "persist": true
}
```

**Response**

```json
{
  "answer": "...",
  "tools_used": ["knowledge_retrieval_tool"],
  "session_id": "..."
}
```

## 项目结构（Agent 相关）

```
agent/
├── main.py
├── api/agent_routes.py
├── services/agent_service.py
├── services/redis_service.py
├── agents/workflow.py
└── tools/retrieval_tool.py   → rag_toolkit.client
```

详见 [docs/AGENT_PACKAGE.md](AGENT_PACKAGE.md)。
