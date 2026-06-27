"""
数据库连接与会话管理。

使用 SQLAlchemy 连接 MySQL，提供 FastAPI 依赖注入用的 get_db。
"""

import logging
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

import rag_toolkit.config.settings as settings

logger = logging.getLogger(__name__)

Base = declarative_base()      #declarative_base()是一个函数，它返回一个基类，通常命名为Base，之后定义的所有模型类都继承自它，通过继承 Base，SQLAlchemy 能够自动识别哪些类是“数据库模型”，从而将它们映射到数据库表，简单理解就是建表前置步骤

engine = create_engine(                   #engine用于连接数据库
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=settings.DB_ECHO,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)   #创建一个会话工厂，专门用于操作数据的，对其进行增删改


def get_db() -> Generator[Session, None, None]:
    """FastAPI 依赖：每个请求一个数据库会话，结束后自动关闭。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """创建所有表（开发环境可用；生产建议用 Alembic 迁移）。"""
    # 延迟导入，确保模型已注册到 Base.metadata
    from rag_toolkit.models import chat_model  # noqa: F401
    from rag_toolkit.models import file_task_model  # noqa: F401

    Base.metadata.create_all(bind=engine)
    logger.info("数据库表已就绪（chat_messages, file_tasks）")
