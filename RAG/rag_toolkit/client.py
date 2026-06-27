"""
RAG HTTP 客户端 — Agent 层通过 HTTP 调用知识库，不直接加载向量检索实现。

阶段 C：knowledge_retrieval_tool → POST /api/retrieve → rag_toolkit.services
"""

from __future__ import annotations

import logging
import os

import httpx

from rag_toolkit.schemas import RetrieveRequest, RetrieveResponse

logger = logging.getLogger("rag.retrieval")

_DEFAULT_BASE_URL = "http://127.0.0.1:8001"
_DEFAULT_TIMEOUT = 60.0


def _base_url() -> str:
    return os.getenv("RAG_API_BASE_URL", _DEFAULT_BASE_URL).rstrip("/")


def _timeout() -> float:
    return float(os.getenv("RAG_API_TIMEOUT", str(_DEFAULT_TIMEOUT)))


def retrieve_http(query: str, top_k: int | None = None) -> RetrieveResponse:
    """调用 POST /api/retrieve，返回结构化检索结果。"""
    payload = RetrieveRequest(query=query.strip(), top_k=top_k)
    url = f"{_base_url()}/api/retrieve"
    logger.info("HTTP 检索请求 %s query=%r top_k=%s", url, payload.query, payload.top_k)

    with httpx.Client(timeout=_timeout()) as client:                     #上面是确定传来消息的检索格式和输出格式，在这里才是真正的通过HTTP来调用rag_toolkit
        response = client.post(url, json=payload.model_dump(exclude_none=True))
        response.raise_for_status()
        result = RetrieveResponse.model_validate(response.json())

    logger.info("HTTP 检索完成 count=%d", result.count)
    return result


def format_for_agent(query: str, top_k: int | None = None) -> str:
    """Agent 工具入口：HTTP 检索并返回格式化字符串。"""
    try:
        return retrieve_http(query, top_k=top_k).formatted              #返回的结果是怎么传入到agent那边的窗口去的呢？🤔
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:200]
        logger.error("RAG HTTP 错误 status=%s body=%s", exc.response.status_code, detail)
        return f"知识库检索失败（HTTP {exc.response.status_code}）。"
    except httpx.RequestError as exc:
        logger.error("RAG HTTP 不可达 base=%s err=%s", _base_url(), exc)
        return f"知识库检索服务不可用，请确认 API 已启动（RAG_API_BASE_URL={_base_url()}）。"
