"""Agent 平台 API（健康检查等）。"""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from agent.config.settings import RAG_API_BASE_URL
from agent.core.logging_config import get_logger

logger = get_logger("app")

router = APIRouter(prefix="/api", tags=["platform"])


@router.get("/health", summary="Agent 服务健康检查")
async def health_check():
    return JSONResponse(
        {
            "status": "ok",
            "service": "agent-api",
            "rag_api_base_url": RAG_API_BASE_URL,
        }
    )
