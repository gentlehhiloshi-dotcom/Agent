# RAG 工具包（rag_toolkit）

**独立 RAG 服务包**：负责检索、入库、向量库、RAG 问答。

Agent 包通过 **`rag_toolkit.client`** 调用，不直接 import 本包 `services/`。

## 目录

```
rag_toolkit/
├── main.py              FastAPI 入口 :8001
├── config/              配置
├── core/                日志、异常
├── api/routes.py        upload / retrieve / chat / admin
├── services/            切分、向量、检索、解析、入库…
├── models/              ORM
├── database/            MySQL
├── utils/
├── tasks/               Celery（仅此一处，根目录无 tasks/）
├── client.py            ← 给 Agent 用的 HTTP 客户端
├── schemas.py           /api/retrieve 契约
├── retrieval.py         进程内 retrieve（服务端用）
└── types.py             RetrievedChunk
```

## Agent 侧用法

```python
from rag_toolkit.client import format_for_agent

text = format_for_agent("有没有 FastAPI 资料？")
```

## 启动

```bash
python -m rag_toolkit.main
celery -A rag_toolkit.tasks.celery_app worker -Q ingest -l info
```
