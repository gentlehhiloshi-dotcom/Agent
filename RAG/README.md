# 企业级 RAG + Agent

**两个独立包，放在一个仓库里：**

| 包 | 职责 | 入口 |
|----|------|------|
| **`rag_toolkit/`** | 检索、上传、入库、向量、RAG 问答 | `python -m rag_toolkit.main` (:8001) |
| **`agent/`** | LangGraph Agent，**只**通过 `rag_toolkit.client` 调 RAG | `python main.py` (:8000) |

```
RAG/
├── rag_toolkit/          ← 学 RAG
│   ├── main.py
│   ├── config/ core/ api/ services/ models/ database/ utils/ tasks/
│   ├── client.py         ← Agent 唯一允许的 RAG 入口
│   └── schemas.py types.py retrieval.py
│
├── agent/                ← 学 Agent
│   ├── main.py
│   ├── config/ core/ api/ services/ database/ models/
│   ├── agents/           LangGraph
│   └── tools/            工具（检索 → rag_toolkit.client）
│
├── main.py               兼容入口 → agent.main
├── static/               UI（挂在 RAG 服务 /ui）
└── docker-compose.yml    rag-api + agent-api + worker
```

**已删除的重复目录：** `app/`、`agents/`、`tools/`、`services/`、`tasks/`（根目录）

---

## 启动

```bash
# 基础设施
docker compose up -d mysql redis chroma

# RAG 服务
python -m rag_toolkit.main

# Celery 入库
celery -A rag_toolkit.tasks.celery_app worker -Q ingest -l info -P solo

# Agent 服务
python main.py
```

---

## 依赖边界

```
agent/tools/retrieval_tool.py
  → rag_toolkit.client.format_for_agent()
  → HTTP POST /api/retrieve
  → rag_toolkit.services（Agent 不 import）
```

Agent **禁止** `import rag_toolkit.services`；只能 `import rag_toolkit.client`。

---

## 文档

- [docs/RAG_TOOLKIT.md](docs/RAG_TOOLKIT.md)
- [docs/AGENT_FLOW.md](docs/AGENT_FLOW.md)
