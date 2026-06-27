"""Agent 应用配置（RAG 实现已迁至 rag_toolkit 独立服务）。"""

import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

load_dotenv()

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def _resolve_data_path(env_value: str | None, default: str) -> str:
    raw = (env_value or default).strip()
    path = Path(raw)
    if not path.is_absolute():
        path = _PROJECT_ROOT / path
    return str(path.resolve())


# ---------- Agent LLM ----------
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "deepseek").lower()
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "2048"))

# ---------- MySQL（Agent 聊天记录持久化 + database_query_tool） ----------
MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "rag_chat")


def _build_database_url() -> str:
    user = quote_plus(MYSQL_USER)
    password = quote_plus(MYSQL_PASSWORD)
    return (
        f"mysql+pymysql://{user}:{password}@{MYSQL_HOST}:{MYSQL_PORT}"
        f"/{MYSQL_DATABASE}?charset=utf8mb4"
    )


DATABASE_URL = os.getenv("DATABASE_URL") or _build_database_url()
DB_ECHO = os.getenv("DB_ECHO", "false").lower() in ("1", "true", "yes")

# ---------- Redis（Agent 会话） ----------
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")

# ---------- Agent ----------
AGENT_MAX_STEPS = int(os.getenv("AGENT_MAX_STEPS", "8"))
AGENT_STATE_TTL_SECONDS = int(os.getenv("AGENT_STATE_TTL_SECONDS", "3600"))

# ---------- 调用独立 RAG 服务 ----------
RAG_API_BASE_URL = os.getenv("RAG_API_BASE_URL", "http://127.0.0.1:8001").rstrip("/")
RAG_API_TIMEOUT = float(os.getenv("RAG_API_TIMEOUT", "60"))

# ---------- read_file_tool 读取 uploads（与 RAG 服务共享目录） ----------
UPLOAD_DIR = _resolve_data_path(os.getenv("UPLOAD_DIR"), "./uploads")

# ---------- 日志 ----------
LOG_DIR = _resolve_data_path(os.getenv("LOG_DIR"), "./logs")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
AGENT_API_PORT = int(os.getenv("AGENT_API_PORT", "8000"))
