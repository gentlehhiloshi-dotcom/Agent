"""
文档入库 Celery 异步任务。

索引写入 Chroma 且 HNSW 验收通过后，才标记 success。
"""

import logging

import rag_toolkit.config.settings as settings
from rag_toolkit.database.connection import SessionLocal
from rag_toolkit.services.index_service import IndexService
from rag_toolkit.services.ingest_service import IngestService
from rag_toolkit.services.status_service import StatusService
from rag_toolkit.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    name="rag_toolkit.tasks.ingest_tasks.process_ingest_task",
    bind=True,
    max_retries=0,
)
def process_ingest_task(
    self,
    task_id: str,
    file_path: str,
    filename: str,
    extension: str,
) -> dict:
    status_service = StatusService()
    ingest_service = IngestService()
    index_service = IndexService()
    db = SessionLocal()

    try:
        status_service.update_status(db, task_id, "processing")

        num_chunks = ingest_service.run_pipeline(file_path, filename, extension)

        if not index_service.verify_task_indexed(filename, num_chunks):
            raise RuntimeError(
                f"向量索引未就绪：{filename}，期望 {num_chunks} 块，"
                f"请确认 Chroma Server 已启动（{settings.CHROMA_SERVER_URL}）"
            )

        status_service.update_status(
            db,
            task_id,
            "success",
            num_chunks=num_chunks,
        )
        logger.info(
            "索引完成 task_id=%s file=%s chunks=%d chroma=%s",
            task_id,
            filename,
            num_chunks,
            settings.CHROMA_SERVER_URL,
        )
        return {
            "task_id": task_id,
            "status": "success",
            "index_status": "ready",
            "num_chunks": num_chunks,
        }

    except Exception as e:
        logger.exception("异步入库失败 task_id=%s", task_id)
        status_service.update_status(
            db,
            task_id,
            "failed",
            error_message=str(e),
        )
        return {
            "task_id": task_id,
            "status": "failed",
            "index_status": "failed",
            "error": str(e),
        }

    finally:
        db.close()
