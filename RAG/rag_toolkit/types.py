"""RAG 工具包公开数据类型。"""

from dataclasses import dataclass


@dataclass
class RetrievedChunk:
    """向量检索结果块。"""

    chunk_id: str
    text: str
    filename: str
    chunk_index: int
    score: float
    filename_hit: bool = False
