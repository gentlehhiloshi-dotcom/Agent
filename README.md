# 企业级 RAG + LangGraph Agent 知识库系统

全栈企业级 RAG 与 AI Agent 项目：**文档上传入库 → 向量检索 → RAG 问答**，以及 **LangGraph + Tool Calling 多步推理 Agent**。前后端分离，支持 Docker 一键部署基础设施。

## 功能概览

| 模块 | 说明 |
|------|------|
| **RAG 服务** (`rag_toolkit`, :8001) | 文档上传、解析、切分、Embedding、ChromaDB 检索、RAG 问答 |
| **Agent 服务** (`agent`, :8000) | LangGraph 工作流，自动选择检索 / 读文件 / 查库等工具 |
| **Celery Worker** | 异步文档入库，避免上传阻塞 API |
| **Next.js 前端** (:3000) | Hello Kitty 主题 UI，RAG / Agent 双模式、会话持久化、文档上传 |
| **MySQL** | 聊天记录、入库任务状态 |
| **Redis** | Agent 多轮会话状态、Celery 队列 |
| **ChromaDB** | 向量存储与语义检索 |

## 架构

```
┌─────────────────────────────────────────────────────────────┐
│  frontend (Next.js :3000)                                   │
│  /api/*  →  代理到 RAG :8001 与 Agent :8000                  │
└──────────────────────────┬──────────────────────────────────┘
                           │
         ┌─────────────────┴─────────────────┐
         ▼                                   ▼
┌─────────────────┐                 ┌─────────────────┐
│  rag_toolkit    │  HTTP /retrieve │  agent          │
│  :8001          │ ◄────────────── │  :8000          │
│  上传·入库·RAG   │                 │  LangGraph Agent │
└────────┬────────┘                 └────────┬────────┘
         │                                   │
         └───────────┬───────────────────────┘
                     ▼
    MySQL · Redis · ChromaDB · uploads/
```

Agent **仅通过** `rag_toolkit.client` 调用 RAG 检索，不直接 import RAG 内部 service，边界清晰。

## 仓库结构

```
Agent/
├── README.md                 # 本文件
├── .gitignore
├── frontend/                 # Next.js 前端
│   ├── app/                  # 页面与 /api 双后端代理
│   ├── components/           # Hello Kitty Dashboard UI
│   ├── lib/                  # API 封装、会话 localStorage
│   └── .env.example
└── RAG/                      # Python 后端（双服务）
    ├── rag_toolkit/          # RAG 包：上传、入库、检索、/api/chat
    ├── agent/                # Agent 包：LangGraph、tools、/api/agent/chat
    ├── docs/                 # AGENT_FLOW、RAG_TOOLKIT 等文档
    ├── docker-compose.yml    # MySQL + Redis + Chroma + 双 API + Worker
    ├── uploads/              # 用户上传目录（git 忽略，保留 .gitkeep）
    ├── .env.example
    └── README.md             # 后端包结构说明
```

## 环境要求

- **Python** 3.10+
- **Node.js** 18+（前端）
- **MySQL** 8.x
- **Redis** 6+
- **Docker Desktop**（推荐，用于 MySQL / Redis / Chroma）
- **DeepSeek 或 OpenAI API Key**（LLM 推理）

## 快速开始（本地开发）

### 1. 克隆与配置

```powershell
git clone <your-repo-url>
cd Agent
```

```powershell
# 后端环境变量
cd RAG
copy .env.example .env
# 编辑 .env：填入 DEEPSEEK_API_KEY 或 OPENAI_API_KEY、MySQL 密码等

# 前端环境变量
cd ..\frontend
copy .env.example .env.local
```

### 2. 启动基础设施

在 `RAG` 目录：

```powershell
docker compose up -d mysql redis chroma
```

> Windows 本地开发时，若不用 Docker 跑 Chroma，可执行 `scripts\run_chroma_server.bat`（默认端口 **8002**，与 RAG API :8001 错开）。  
> MySQL 也可使用本机 MySQL80 服务，需与 `.env` 中账号一致。

### 3. 安装 Python 依赖并启动后端

```powershell
cd RAG
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# 终端 1 — RAG 服务
python -m rag_toolkit.main

# 终端 2 — Celery 入库 Worker
celery -A rag_toolkit.tasks.celery_app worker -Q ingest -l info -P solo

# 终端 3 — Agent 服务
python -m uvicorn agent.main:app --host 0.0.0.0 --port 8000 --no-reload
```

### 4. 启动前端

```powershell
cd frontend
npm install
npm run dev
```

浏览器打开 [http://localhost:3000](http://localhost:3000)。

### 5. 使用流程

1. 在界面中上传 PDF / Word / PPT / 图片 / TXT（需 Celery + Redis 正常）
2. 等待入库与索引完成
3. 切换 **Agent** 或 **RAG** 模式进行问答
4. 左侧会话列表支持新建、切换、重命名、删除；聊天记录保存在浏览器 `localStorage`

## Docker 全栈（可选）

在 `RAG` 目录配置好 `.env` 后：

```powershell
docker compose up -d
```

| 服务 | 地址 |
|------|------|
| RAG API 文档 | http://localhost:8001/docs |
| RAG 内置 UI | http://localhost:8001/ui/ |
| Agent API 文档 | http://localhost:8000/docs |

前端仍需单独 `npm run dev` 或 `npm run build && npm start`。

## 主要 API

### RAG — `POST /api/chat`

```json
{ "question": "知识库里有什么？", "session_id": "optional-uuid" }
```

### Agent — `POST /api/agent/chat`

```json
{ "question": "总结 uploads 下的文档", "session_id": "optional-uuid", "persist": true }
```

### 上传 — `POST /api/upload/batch`

multipart 批量上传，返回 Celery 任务 ID，可轮询任务状态。

更多细节见 [RAG/docs/AGENT_FLOW.md](RAG/docs/AGENT_FLOW.md) 与 [RAG/docs/RAG_TOOLKIT.md](RAG/docs/RAG_TOOLKIT.md)。

## 常用环境变量

| 变量 | 默认 | 说明 |
|------|------|------|
| `RAG_API_PORT` | 8001 | RAG 服务端口 |
| `AGENT_API_PORT` | 8000 | Agent 服务端口 |
| `CHROMA_PORT` | 8002 | 本地 Chroma 端口（勿与 RAG 冲突） |
| `LLM_PROVIDER` | deepseek | `deepseek` 或 `openai` |
| `EMBEDDING_PROVIDER` | local | `local`（Sentence-Transformers）或 `openai` |
| `AGENT_MAX_STEPS` | 8 | Agent 最大推理步数 |
| `RAG_TOP_K` | 6 | 检索返回块数 |

完整列表见 [RAG/.env.example](RAG/.env.example)。

## 不会提交到 Git 的内容

以下已通过 `.gitignore` 排除，**请勿手动 `git add -f` 强制提交**：

- `.env` / `.env.local`（API Key、数据库密码）
- `RAG/uploads/` 下用户上传的 PDF、Word 等
- `RAG/data/` 向量库与 Chroma 持久化数据
- `RAG/logs/` 运行日志
- 仓库根目录的设计稿（如 `Agent流程图.docx` / `.pdf`）
- 个人笔记 `说明.txt`

## 发布到 GitHub

```powershell
cd Agent
git init
git add .
git status   # 确认无 .env、uploads、pdf/docx 等敏感文件
git commit -m "Initial commit: enterprise RAG + Agent full stack"
git branch -M main
git remote add origin https://github.com/<user>/<repo>.git
git push -u origin main
```

推送前务必检查 `git status`，确保 `.env` 与用户文档未被跟踪。

## 许可证

MIT（可按需修改）。若用于生产环境，请自行评估 LLM API 成本、数据合规与访问控制。
