"""
聊天历史持久化服务。

负责 chat_messages 表的增删查。
"""

import logging

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from rag_toolkit.models.chat_model import ChatMessage, ChatMessageRead

logger = logging.getLogger(__name__)


class ChatHistoryService:
    """MySQL 聊天记录 CRUD。"""

    def save_message(
        self,
        db: Session,
        session_id: str,
        role: str,
        content: str,
    ) -> ChatMessage:
        """保存一条聊天消息。"""
        msg = ChatMessage(
            session_id=session_id,
            role=role,
            content=content,
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)
        logger.debug("已保存消息 session=%s role=%s id=%s", session_id, role, msg.id)
        return msg

    def get_recent_messages(
        self,
        db: Session,
        session_id: str,
        limit: int,
    ) -> list[ChatMessage]:
        """
        获取会话最近若干条消息（按时间正序返回，便于拼接上下文）。

        limit: 最多条数（含 user 与 assistant）。
        """
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(desc(ChatMessage.created_at))
            .limit(limit)
        )
        rows = list(db.scalars(stmt).all())
        rows.reverse()
        return rows

    def get_session_history(
        self,
        db: Session,
        session_id: str,
        limit: int | None = None,
    ) -> list[ChatMessageRead]:
        """获取会话完整/最近历史，转为 Pydantic 列表。"""
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at)
        )
        if limit:
            # 子查询取最近 limit 条再正序
            recent = self.get_recent_messages(db, session_id, limit)
            return [ChatMessageRead.model_validate(m) for m in recent]

        rows = db.scalars(stmt).all()
        return [ChatMessageRead.model_validate(m) for m in rows]

    def delete_session(self, db: Session, session_id: str) -> int:
        """删除会话的全部聊天记录，返回删除条数。"""
        stmt = select(ChatMessage).where(ChatMessage.session_id == session_id)
        rows = list(db.scalars(stmt).all())
        for row in rows:
            db.delete(row)
        db.commit()
        logger.info("已删除会话 %s 的 %d 条消息", session_id, len(rows))
        return len(rows)
