"""
多轮对话记忆服务。

将最近 N 轮聊天记录格式化为上下文，供 RAG Prompt 拼接。
"""

import logging

import rag_toolkit.config.settings as settings
from rag_toolkit.models.chat_model import ChatMessage

logger = logging.getLogger(__name__)

_ROLE_LABEL = {"user": "用户", "assistant": "助手"}


class MemoryService:
    """会话记忆与上下文拼接。"""

    def __init__(self) -> None:
        # 一轮 = 一次用户提问 + 一次助手回复 = 2 条消息
        self.memory_rounds = settings.CHAT_MEMORY_ROUNDS
        self.max_messages = self.memory_rounds * 2

    def build_history_context(
        self,
        messages: list[ChatMessage],
        current_question: str,
    ) -> str:
        """
        将历史消息格式化为 Prompt 中的【历史对话】块。

        若最后一条为当前用户消息（与 current_question 相同），则排除，避免与【用户问题】重复。
        """
        context_messages = self._exclude_current_user_turn(messages, current_question)
        if not context_messages:
            return ""

        lines: list[str] = []
        for msg in context_messages:
            label = _ROLE_LABEL.get(msg.role, msg.role)
            lines.append(f"{label}：{msg.content.strip()}")

        return "\n".join(lines)

    def _exclude_current_user_turn(
        self,
        messages: list[ChatMessage],
        current_question: str,
    ) -> list[ChatMessage]:
        """去掉末尾与当前问题重复的 user 消息。"""
        if not messages:
            return []

        trimmed = list(messages)
        last = trimmed[-1]
        if (
            last.role == "user"
            and last.content.strip() == current_question.strip()
        ):
            trimmed = trimmed[:-1]

        # 只保留最近 N 轮（最多 max_messages 条）
        if len(trimmed) > self.max_messages:
            trimmed = trimmed[-self.max_messages :]

        return trimmed

    def get_memory_limit(self) -> int:
        """查询历史时使用的最大消息条数（含当前轮用户消息）。"""
        return self.max_messages + 1
