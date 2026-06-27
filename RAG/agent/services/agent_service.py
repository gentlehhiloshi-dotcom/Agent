"""
Agent 业务服务。

编排 LangGraph 工作流、Redis 会话状态与 MySQL 聊天记录持久化。
"""

from __future__ import annotations

import uuid
from typing import Any

from agent.agents.workflow import run_agent
from agent.core.logging_config import get_logger
from agent.database.connection import SessionLocal
from agent.models.chat_model import ChatMessage
from agent.services.redis_service import RedisStateService

logger = get_logger("agent")
error_logger = get_logger("error")


class AgentService:
    """企业级 Agent 对话服务。"""

    def __init__(self) -> None:
        self._redis = RedisStateService()

    def chat(
        self,
        question: str,
        session_id: str | None = None,
        persist: bool = True,
    ) -> dict[str, Any]:
        question = question.strip()
        if not question:
            raise ValueError("问题不能为空")

        sid = session_id or str(uuid.uuid4())
        history = self._load_history(sid)

        result = run_agent(question=question, history=history)
        answer = result["answer"]
        tools_used = result["tools_used"]

        updated_history = history + [
            {"role": "user", "content": question},
            {"role": "assistant", "content": answer},
        ]

        if persist:
            self._persist_session(sid, updated_history, tools_used, question, answer)           #在这里chat就会把生成出的答案和问题还有工具的调用都给存储到Redis和MySQL，而且这里传入的是update_history

        return {
            "answer": answer,
            "tools_used": tools_used,
            "session_id": sid,
        }

    def _load_history(self, session_id: str) -> list[dict[str, str]]:        #负责调用RedisStateService来读取Redis数据并返回为message列表，然后这个会在chat()函数中被赋值给history，history则会作为参数传入run_agent()
        state = self._redis.load_state(session_id)
        return state.get("messages") or []

    def _persist_session(                                     #定义了写入Redis和MySQL的函数，persist在这是存储的意思
        self,
        session_id: str,
        history: list[dict[str, str]],
        tools_used: list[str],
        question: str,
        answer: str,
    ) -> None:
        try:
            self._redis.save_state(session_id, history, tools_used)
        except Exception:
            error_logger.exception("Redis 状态保存失败 session=%s", session_id)

        try:
            db = SessionLocal()
            db.add(ChatMessage(session_id=session_id, role="user", content=question))
            db.add(ChatMessage(session_id=session_id, role="assistant", content=answer))
            db.commit()
            db.close()
        except Exception:
            error_logger.exception("MySQL 聊天记录保存失败 session=%s", session_id)
