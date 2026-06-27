"""
Celery 应用配置。

Redis 作为 Broker 与 Result Backend。
"""

from celery import Celery

import rag_toolkit.config.settings as settings

celery_app = Celery(
    "rag_ingest",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["rag_toolkit.tasks.ingest_tasks"],
)

celery_app.conf.update(
    task_track_started=True,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_routes={
        "rag_toolkit.tasks.ingest_tasks.process_ingest_task": {"queue": "ingest"},
    },
)
