"""
文档入库流水线服务。

串联：解析 → 切分 → Embedding → ChromaDB，供 Celery Worker 同步调用。
"""

import logging
import os

import rag_toolkit.config.settings as settings
from rag_toolkit.services.chunk_service import ChunkService
from rag_toolkit.services.embedding_service import EmbeddingService
from rag_toolkit.services.parser_service import parse_document
from rag_toolkit.utils.file_utils import ensure_dir

logger = logging.getLogger(__name__)


class IngestService:
    """完整入库流水线（在 Worker 进程中执行）。"""

    def __init__(self) -> None:
        self._chunk_service = ChunkService()
        self._embedding_service = EmbeddingService()

    def run_pipeline(
        self,
        file_path: str,
        filename: str,
        extension: str,
    ) -> int:
        """
        执行解析 → 切分 → 向量化 → 存储。

        Args:
            file_path: 磁盘上的文件路径
            filename: 原始文件名（用于元数据）
            extension: 小写扩展名，如 .pdf

        Returns:
            入库的 chunk 数量

        Raises:
            Exception: 任一步骤失败时抛出，由调用方标记 failed
        """
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"文件不存在：{file_path}")

        logger.info("开始入库流水线：%s", filename)
        content = parse_document(file_path, extension)
        if not content or not content.strip():
            raise ValueError("文档解析后无有效文本")

        chunks = self._chunk_service.chunk_document(content=content, filename=filename)
        if not chunks:
            raise ValueError("文档切分后无有效文本块")

        num_stored = self._embedding_service.embed_and_store(chunks, filename=filename)
        logger.info(
            "流水线完成：%s，入库 %d 块 | chroma=%s",
            filename,
            num_stored,
            settings.CHROMA_SERVER_URL,
        )
        return num_stored
