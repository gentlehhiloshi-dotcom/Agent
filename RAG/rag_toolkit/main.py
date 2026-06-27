"""RAG 服务 FastAPI 入口 — 独立运行在 :8001。"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from rag_toolkit.api.routes import router as rag_router
from rag_toolkit.config.settings import (
    CHROMA_SERVER_URL,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    EMBEDDING_PROVIDER,
    MYSQL_DATABASE,
    RAG_API_PORT,
    RAG_TOP_K,
    UPLOAD_DIR,
)
from rag_toolkit.core.exceptions import register_exception_handlers
from rag_toolkit.core.logging_config import get_logger, setup_logging
from rag_toolkit.database.connection import init_db
from rag_toolkit.utils.file_utils import ensure_dir

setup_logging()
logger = get_logger("app")

ensure_dir(UPLOAD_DIR)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        init_db()
        logger.info("RAG 服务 MySQL 已连接：%s", MYSQL_DATABASE)
    except Exception as e:
        logger.error("RAG 服务 MySQL 初始化失败：%s", e)
        raise
    yield
    logger.info("RAG 服务关闭")


app = FastAPI(
    title="企业级 RAG 知识库服务",
    description="文档上传、异步入库、混合检索、RAG 多轮问答",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(rag_router)

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
if STATIC_DIR.is_dir():
    app.mount("/ui", StaticFiles(directory=STATIC_DIR, html=True), name="ui")


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/ui/")


if __name__ == "__main__":
    logger.info("RAG 服务启动 port=%s chroma=%s top_k=%s", RAG_API_PORT, CHROMA_SERVER_URL, RAG_TOP_K)
    uvicorn.run(
        "rag_toolkit.main:app",
        host="0.0.0.0",
        port=RAG_API_PORT,
        reload=True,
    )
