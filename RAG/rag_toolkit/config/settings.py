"""RAG 服务独立配置（不依赖 app 包）。"""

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


# ---------- 文档上传 ----------
UPLOAD_DIR = _resolve_data_path(os.getenv("UPLOAD_DIR"), "./uploads")
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE_MB", 20)) * 1024 * 1024
MAX_BATCH_FILES = int(os.getenv("MAX_BATCH_FILES", 20))

ALLOWED_EXTENSIONS = {
    ".pdf", ".docx", ".pptx", ".txt",
    ".png", ".jpg", ".jpeg", ".webp", ".bmp",
}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "text/plain",
    "image/png", "image/jpeg", "image/webp", "image/bmp",
}

# ---------- 切分与 Embedding ----------
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 500))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 50))
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "local").lower()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
LOCAL_EMBEDDING_MODEL = os.getenv(
    "LOCAL_EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", 32))

# ---------- Chroma ----------
CHROMA_HOST = os.getenv("CHROMA_HOST", "127.0.0.1")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8002"))
CHROMA_SSL = os.getenv("CHROMA_SSL", "false").lower() in ("1", "true", "yes")
CHROMA_PERSIST_DIR = _resolve_data_path(os.getenv("CHROMA_PERSIST_DIR"), "./data/chroma")
CHROMA_COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "rag_documents")
_scheme = "https" if CHROMA_SSL else "http"
CHROMA_SERVER_URL = f"{_scheme}://{CHROMA_HOST}:{CHROMA_PORT}"

# ---------- 检索 ----------
RAG_TOP_K = int(os.getenv("RAG_TOP_K", 6))
RAG_FETCH_K = int(os.getenv("RAG_FETCH_K", 30))
RAG_FULL_SCAN_MAX = int(os.getenv("RAG_FULL_SCAN_MAX", 500))
RAG_KEYWORD_BOOST_FILENAME = float(os.getenv("RAG_KEYWORD_BOOST_FILENAME", "0.35"))
RAG_KEYWORD_BOOST_BODY = float(os.getenv("RAG_KEYWORD_BOOST_BODY", "0.12"))
RAG_FILENAME_RESERVE_SLOTS = int(os.getenv("RAG_FILENAME_RESERVE_SLOTS", 2))

# ---------- RAG 问答 LLM ----------
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "deepseek").lower()
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "2048"))
CHAT_MEMORY_ROUNDS = int(os.getenv("CHAT_MEMORY_ROUNDS", "5"))

# ---------- MySQL（file_tasks + RAG chat 历史） ----------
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

# ---------- OCR ----------
OCR_ENABLED = os.getenv("OCR_ENABLED", "true").lower() in ("1", "true", "yes")
OCR_LANG = os.getenv("OCR_LANG", "chi_sim+eng")
TESSERACT_CMD = os.getenv("TESSERACT_CMD", "")
PDF_OCR_MIN_CHARS = int(os.getenv("PDF_OCR_MIN_CHARS", "30"))
PDF_OCR_DPI = int(os.getenv("PDF_OCR_DPI", "150"))

# ---------- Celery ----------
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", REDIS_URL)
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://127.0.0.1:6379/1")

# ---------- 日志 ----------
LOG_DIR = _resolve_data_path(os.getenv("LOG_DIR"), "./logs")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# ---------- 服务端口 ----------
RAG_API_PORT = int(os.getenv("RAG_API_PORT", "8001"))
