"""
文件任务状态管理服务。

负责任务创建、状态流转与查询（pending → processing → success / failed）。
"""

import logging
import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from rag_toolkit.models.file_task_model import FileTask, FileTaskRead

logger = logging.getLogger(__name__)

VALID_STATUSES = {"pending", "processing", "success", "failed"}


class StatusService:
    """file_tasks 表 CRUD 与状态机。"""

    def create_task(
        self,
        db: Session,                  #这里直接输入db也行，:session只不过是类型注解，表示它是一个session实例对象
        filename: str,
        saved_path: str,
        task_id: str | None = None,
    ) -> FileTask:
        """创建 pending 状态任务。"""
        task = FileTask(
            task_id=task_id or str(uuid.uuid4()),
            filename=filename,
            saved_path=saved_path,
            status="pending",
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        logger.info("已创建任务 %s，文件：%s", task.task_id, filename)
        return task

    def update_status(
        self,
        db: Session,
        task_id: str,
        status: str,                         #这里的status是作为参数传进来的
        *,
        error_message: str | None = None,
        num_chunks: int = 0,
    ) -> FileTask | None:
        """更新任务状态；success/failed 时写入 finished_at。"""
        if status not in VALID_STATUSES:
            raise ValueError(f"非法状态：{status}")

        task = db.scalar(select(FileTask).where(FileTask.task_id == task_id))
        if not task:
            logger.warning("任务不存在：%s", task_id)
            return None

        task.status = status                             #这里是在把status参数赋值给task的status属性，可是我没有定义status属性，传统python中要定义一个方法的属性需要在方法下def __init__(self,status)，
        if error_message:                                 #这里之所以不用，是因为FileTask这个类在被制定的时候就定义了，任何子类是可以直接继承父类的属性的，更何况task本来就是FileTask的实例对象，
            task.error_message = error_message            #可是我父类也没写def __init__，这是因为SQLAlchemy的机制在制定表长什么样子的时候就不需要我写这个了详细的会在file_task_model.py里进行解释
        if num_chunks:
            task.num_chunks = num_chunks
        if status in ("success", "failed"):
            task.finished_at = datetime.now()

        db.commit()
        db.refresh(task)
        logger.info("任务 %s 状态 → %s", task_id, status)
        return task

    def get_task(self, db: Session, task_id: str) -> FileTaskRead | None:
        """按 task_id 查询任务。"""
        task = db.scalar(select(FileTask).where(FileTask.task_id == task_id))    #db.scalar(FileTask)执行查询并返回单个结果。如果结果为空，返回 None。select(FileTask)：构建一个查询，表示“从 FileTask 对应的表中选择所有列”。where(FileTask.task_id == task_id)：添加过滤条件，要求 task_id 列的值等于传入的 task_id 变量。
        if not task:
            return None
        return FileTaskRead.model_validate(task)
