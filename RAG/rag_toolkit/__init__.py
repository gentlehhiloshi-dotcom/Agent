"""RAG Toolkit — 独立 RAG 服务包 + Agent HTTP 客户端。"""

from rag_toolkit.client import format_for_agent, retrieve_http
from rag_toolkit.types import RetrievedChunk

__all__ = [
    "RetrievedChunk",
    "format_for_agent",
    "retrieve_http",
]
