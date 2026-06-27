"""
文档切分服务。

在 chunk_size / chunk_overlap 约束下，优先按段落、句子边界切分，尽量保持语义完整。
"""

import hashlib
import logging
from dataclasses import dataclass

import rag_toolkit.config.settings as settings
from rag_toolkit.utils.text_utils import (
    merge_units,
    normalize_text,
    split_into_paragraphs,
    split_into_sentences,
)

logger = logging.getLogger("rag.parse")


@dataclass
class TextChunk:
    """单个文本块及其元数据。"""

    chunk_id: str
    text: str
    index: int
    filename: str
    char_start: int
    char_end: int


class ChunkService:
    """语义感知文本切分服务。"""

    def __init__(self) -> None:
        self.chunk_size = settings.CHUNK_SIZE
        # overlap 不超过 chunk_size 的一半，避免重叠过大
        self.overlap = min(settings.CHUNK_OVERLAP, self.chunk_size // 2)

    def chunk_document(self, content: str, filename: str) -> list[TextChunk]:
        """
        将整篇文档切分为带元数据的块列表。

        策略：
        1. 规范化文本
        2. 按段落拆分
        3. 段落过长时按句子拆分并合并至 chunk_size
        4. 块间施加 overlap（在句子边界截取）
        """
        text = normalize_text(content)
        if not text:
            logger.warning("文档 %s 切分后无有效文本", filename)
            return []

        units = self._build_semantic_units(text)
        raw_chunks = self._pack_units_with_overlap(units)

        chunks: list[TextChunk] = []
        search_start = 0
        for idx, chunk_text in enumerate(raw_chunks):
            pos = text.find(chunk_text, search_start)
            if pos < 0:
                pos = text.find(chunk_text)
            char_start = max(pos, 0)
            char_end = char_start + len(chunk_text)
            search_start = char_start + 1

            chunk_id = self._make_chunk_id(filename, idx, chunk_text)
            chunks.append(
                TextChunk(
                    chunk_id=chunk_id,
                    text=chunk_text,
                    index=idx,
                    filename=filename,
                    char_start=char_start,
                    char_end=char_end,
                )
            )

        logger.info(
            "文档 %s 切分完成：%d 个块（chunk_size=%d, overlap=%d）",
            filename,
            len(chunks),
            self.chunk_size,
            self.overlap,
        )
        return chunks

    def _build_semantic_units(self, text: str) -> list[str]:
        """从段落/句子构建不切分的最小语义单元列表。"""
        units: list[str] = []
        for paragraph in split_into_paragraphs(text):
            if len(paragraph) <= self.chunk_size:
                units.append(paragraph)
            else:
                sentences = split_into_sentences(paragraph)
                merged = merge_units(sentences, self.chunk_size, separator="")
                units.extend(merged)
        return units

    def _pack_units_with_overlap(self, units: list[str]) -> list[str]:
        """
        将语义单元打包为最终 chunk，并在块之间施加 overlap。
        """
        if not units:
            return []

        chunks: list[str] = []
        current_parts: list[str] = []
        current_len = 0

        def flush() -> None:
            nonlocal current_parts, current_len
            if current_parts:
                chunks.append("\n\n".join(current_parts))
                current_parts = []
                current_len = 0

        for unit in units:
            sep = "\n\n" if current_parts else ""
            added_len = len(sep) + len(unit)
            if current_parts and current_len + added_len > self.chunk_size:
                flush()
                if chunks and self.overlap > 0:
                    overlap_text = self._tail_overlap(chunks[-1], self.overlap)
                    if overlap_text:
                        current_parts = [overlap_text, unit]
                        current_len = len(overlap_text) + 2 + len(unit)
                        continue
            current_parts.append(unit)
            current_len += added_len

        flush()
        return chunks

    def _tail_overlap(self, text: str, overlap_size: int) -> str:
        """
        从文本末尾截取约 overlap_size 字符，并向前对齐到句子起始位置。
        """
        if overlap_size <= 0:
            return ""
        if len(text) <= overlap_size:
            return text

        tail = text[-overlap_size:]
        sentences = split_into_sentences(tail)
        if len(sentences) > 1:
            return "".join(sentences[1:]) if sentences[0] != tail else sentences[-1]
        return tail

    @staticmethod
    def _make_chunk_id(filename: str, index: int, text: str) -> str:
        """生成稳定的 chunk 唯一 ID。"""
        digest = hashlib.sha256(f"{filename}:{index}:{text[:64]}".encode()).hexdigest()[:16]
        safe_name = hashlib.md5(filename.encode()).hexdigest()[:8]
        return f"{safe_name}_{index}_{digest}"
