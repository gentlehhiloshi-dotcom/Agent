"""
知识库检索工具。

阶段 C：通过 HTTP 调用 POST /api/retrieve，不直接 import 向量检索实现。
"""

from langchain_core.tools import tool

from rag_toolkit.client import format_for_agent


@tool
def knowledge_retrieval_tool(query: str) -> str:
    """
    从企业知识库中检索与问题相关的文档片段。

    适用场景：产品手册、内部文档、已摄入资料的内容问答。
    参数 query: 检索关键词或自然语言问题。
    """
    return format_for_agent(query)
