"""
向量索引就绪状态服务。

Celery 入库 success 前必须 HNSW 可检索条数 = metadata 条数。
/chat 仅检查任务队列与库非空，不在查询路径重建索引。
"""

import logging

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from rag_toolkit.models.file_task_model import FileTask
from rag_toolkit.services.embedding_service import EmbeddingService

logger = logging.getLogger(__name__)


class IndexService:
    """索引任务与向量库就绪检查。"""

    def __init__(self) -> None:
        self._embedding = EmbeddingService()

    def count_active_tasks(self, db: Session) -> tuple[int, int]:
        pending = db.scalar(
            select(func.count()).select_from(FileTask).where(FileTask.status == "pending")
        ) or 0
        processing = db.scalar(
            select(func.count())
            .select_from(FileTask)
            .where(FileTask.status == "processing")
        ) or 0
        return pending, processing

    def get_status(self, db: Session) -> dict:
        try:
            pending, processing = self.count_active_tasks(db)
            vector_count = self._embedding.refresh_collection()
            health = self._embedding.get_index_health()

            if processing > 0:
                index_status = "indexing"
                ready = False
                message = f"向量索引构建中（{processing} 个任务处理中），请稍后再查询。"
            elif pending > 0:
                index_status = "pending"
                ready = False
                message = f"有 {pending} 个文档等待索引，请稍后再查询。"
            elif vector_count == 0:
                index_status = "empty"
                ready = False
                message = "知识库为空，请先上传文档。"
            elif not health["healthy"]:
                index_status = "degraded"
                ready = True
                message = (
                    f"索引可查询但 HNSW 不完整（metadata={health['metadata_count']}，"
                    f"可检索={health['searchable_count']}），建议 POST /api/admin/repair-chroma。"
                )
            else:
                index_status = "ready"
                ready = True
                message = "索引已就绪，可以查询。"

            return {
                "ready": ready,
                "index_status": index_status,
                "pending_tasks": pending,
                "processing_tasks": processing,
                "vector_count": vector_count,
                "searchable_count": health["searchable_count"],
                "index_healthy": health["healthy"],
                "message": message,
            }
        finally:
            self._embedding.release_after_read()

    def assert_ready_for_query(self, db: Session) -> int:
        try:
            pending, processing = self.count_active_tasks(db)
            if processing > 0 or pending > 0:
                raise HTTPException(
                    status_code=503,
                    detail=(
                        "文档索引尚未完成，请等待入库任务 success 后再查询。"
                        f"（排队 {pending}，处理中 {processing}）"
                    ),
                )

            vector_count = self._embedding.refresh_collection()
            if vector_count == 0:
                raise HTTPException(
                    status_code=400,
                    detail="知识库为空，请先通过 /api/upload 上传文档并完成索引",
                )
            return vector_count
        finally:
            self._embedding.release_after_read()

    def verify_task_indexed(self, filename: str, expected_chunks: int) -> bool:
        """Celery 入库后验收：向量块数与 HNSW 状态。"""
        return self._embedding.verify_document_indexed(filename, expected_chunks)