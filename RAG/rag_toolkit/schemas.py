"""RAG HTTP API 请求/响应模型（服务端与客户端共享）。"""

from pydantic import BaseModel, Field

from rag_toolkit.types import RetrievedChunk


class ChunkSchema(BaseModel):
    chunk_id: str
    text: str
    filename: str
    chunk_index: int
    score: float
    filename_hit: bool = False

    @classmethod
    def from_chunk(cls, chunk: RetrievedChunk) -> "ChunkSchema":
        return cls(
            chunk_id=chunk.chunk_id,
            text=chunk.text,
            filename=chunk.filename,
            chunk_index=chunk.chunk_index,
            score=chunk.score,
            filename_hit=chunk.filename_hit,
        )


class RetrieveRequest(BaseModel):
    query: str = Field(..., min_length=1, description="检索问题或关键词")
    top_k: int | None = Field(None, ge=1, le=50, description="返回条数，默认读 RAG_TOP_K")


class RetrieveResponse(BaseModel):
    query: str
    count: int = Field(..., ge=0)
    chunks: list[ChunkSchema] = Field(default_factory=list)
    formatted: str = Field(..., description="带来源信息的格式化文本，供 Agent 直接使用")
