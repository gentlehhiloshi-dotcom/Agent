"""
RAG 检索 — 进程内 API（服务端使用）。

供 POST /api/retrieve 与 POST /api/chat 在 API 进程内直接调用。
Agent 工具应使用 rag_toolkit.client（HTTP），不要 import 本模块。
"""
from rag_toolkit.services.retrieval_service import (
    format_context,
    format_context_with_sources,
    retrieve,
)
from rag_toolkit.types import RetrievedChunk


def format_for_agent(query: str, top_k: int | None = None) -> str:
    """检索知识库并格式化为 Agent 工具返回字符串。"""
    chunks = retrieve(query, top_k=top_k)
    return format_context_with_sources(chunks)


__all__ = [
    "RetrievedChunk",
    "retrieve",
    "format_context",
    "format_context_with_sources",
    "format_for_agent",
]
