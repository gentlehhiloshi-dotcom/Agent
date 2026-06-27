"""RAG Celery 异步任务。"""

from rag_toolkit.tasks.celery_app import celery_app

__all__ = ["celery_app"]
