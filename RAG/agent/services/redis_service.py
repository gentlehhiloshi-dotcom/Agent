"""
Redis 会话状态服务。

用于 Agent 多轮对话的状态持久化（消息摘要、工具调用记录）。
"""

from __future__ import annotations

import json
import logging
from typing import Any

import agent.config.settings as settings
import redis

logger = logging.getLogger(__name__)


class RedisStateService:
    """Agent 会话状态读写。"""

    _KEY_PREFIX = "agent:session:"

    def __init__(self) -> None:
        self._ttl = settings.AGENT_STATE_TTL_SECONDS
        self._client: redis.Redis | None = None

    @property
    def client(self) -> redis.Redis:
        if self._client is None:
            self._client = redis.Redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
            )
        return self._client

    def _key(self, session_id: str) -> str:
        return f"{self._KEY_PREFIX}{session_id}"

    def load_state(self, session_id: str) -> dict[str, Any]:
        raw = self.client.get(self._key(session_id))                 #self.client.get(...) 是 Redis 客户端 的方法，从 Redis 服务器获取 key 对应的 字符串值（JSON 格式）。
        if not raw:
            return {"messages": [], "tools_used": []}
        try:
            return json.loads(raw)                                  #把这个json字符串值解析成Python字典，所以读取Redis后最终会返回的是一个Redis数据的字典
        except json.JSONDecodeError:
            logger.warning("Redis 状态解析失败 session=%s", session_id)
            return {"messages": [], "tools_used": []}

    def save_state(
        self,
        session_id: str,
        messages: list[dict[str, str]],
        tools_used: list[str],
    ) -> None:
        payload = {
            "messages": messages[-20:],
            "tools_used": tools_used,
        }
        self.client.setex(
            self._key(session_id),
            self._ttl,
            json.dumps(payload, ensure_ascii=False),
        )
