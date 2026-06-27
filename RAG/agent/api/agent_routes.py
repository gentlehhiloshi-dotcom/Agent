"""
Agent API 路由。

POST /api/agent/chat
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from agent.core.logging_config import get_logger
from agent.services.agent_service import AgentService

logger = get_logger("agent")

router = APIRouter(prefix="/api/agent", tags=["agent"])

_agent_service = AgentService()


class AgentChatRequest(BaseModel):
    question: str = Field(..., min_length=1, description="用户问题")
    session_id: str | None = Field(default=None, description="会话 ID，用于多轮对话")
    persist: bool = Field(default=True, description="是否持久化到 Redis / MySQL")


class AgentChatResponse(BaseModel):
    answer: str = Field(..., description="最终回答")
    tools_used: list[str] = Field(default_factory=list, description="本次调用的工具列表")
    session_id: str = Field(..., description="会话 ID")


@router.post(
    "/chat",
    response_model=AgentChatResponse,
    summary="Agent 智能对话",
    description="LangGraph Agent：自动判断是否调用知识库/文件/数据库工具并返回答案。",
)
async def agent_chat(body: AgentChatRequest) -> AgentChatResponse:
    if not body.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    logger.info(
        "Agent 对话请求 session=%s persist=%s question_len=%d",
        body.session_id,
        body.persist,
        len(body.question),
    )
    result = _agent_service.chat(
        question=body.question,
        session_id=body.session_id,
        persist=body.persist,
    )
    logger.info(
        "Agent 对话完成 session=%s tools=%s answer_len=%d",
        result["session_id"],
        result["tools_used"],
        len(result["answer"]),
    )
    return AgentChatResponse(
        answer=result["answer"],
        tools_used=result["tools_used"],
        session_id=result["session_id"],
    )
