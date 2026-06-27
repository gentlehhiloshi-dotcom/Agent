"""Agent 服务 FastAPI 入口 — 独立运行在 :8000。"""

from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agent.api.agent_routes import router as agent_router
from agent.api.routes import router as platform_router
from agent.config.settings import (
    AGENT_API_PORT,
    LLM_MODEL,
    LLM_PROVIDER,
    MYSQL_DATABASE,
    RAG_API_BASE_URL,
)
from agent.core.exceptions import register_exception_handlers
from agent.core.logging_config import get_logger, setup_logging
from agent.database.connection import init_db

setup_logging()
logger = get_logger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        init_db()
        logger.info("Agent 服务 MySQL 已连接：%s", MYSQL_DATABASE)
    except Exception as e:
        logger.error("Agent MySQL 初始化失败：%s", e)
        raise
    yield
    logger.info("Agent 服务关闭")


app = FastAPI(
    title="企业级 LangGraph Agent 服务",
    description="Agent 智能对话；知识库检索经 HTTP 调用 rag_toolkit",
    version="2.1.0",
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

app.include_router(platform_router)
app.include_router(agent_router)


def run() -> None:
    logger.info("=" * 50)
    logger.info("Agent 服务启动 port=%s llm=%s/%s", AGENT_API_PORT, LLM_PROVIDER, LLM_MODEL)
    logger.info("RAG 服务地址：%s", RAG_API_BASE_URL)
    logger.info("接口文档：http://127.0.0.1:%s/docs", AGENT_API_PORT)
    logger.info("=" * 50)
    uvicorn.run("agent.main:app", host="0.0.0.0", port=AGENT_API_PORT, reload=True)


if __name__ == "__main__":
    run()
