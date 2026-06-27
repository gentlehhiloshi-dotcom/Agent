"""
RAG Agent 定义。

配置 LangChain Chat Model（OpenAI Function Calling）与系统提示词。
"""

from __future__ import annotations

import agent.config.settings as settings
from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI


def get_system_prompt() -> str:             #这个似乎是被workflow.py中的build_system_message()调用
    """Agent 系统提示词。"""
    return """你是企业级 AI 助手，负责回答用户关于内部知识库、上传文件和数据库记录的问题。

工作流程：
1. 分析用户问题，判断是否需要调用工具。
2. 需要事实依据时，优先使用 knowledge_retrieval_tool 检索知识库。
3. 用户明确给出文件名时，使用 read_file_tool 读取 uploads 目录文件。
4. 需要结构化数据（如聊天记录统计）时，使用 database_query_tool 执行 SELECT。
5. 综合工具结果给出准确、简洁的中文回答；若工具无结果，如实说明。

约束：
- 不要编造知识库中不存在的内容。
- database_query_tool 只能执行 SELECT。
- 可多次调用工具进行多步推理，直到信息足够再给出最终答案。"""


def build_llm() -> ChatOpenAI:                       #这个函数的作用其实就是创建一个langchain的支持tool calling的chat模型类，只要是这个类的实例就能够实现function calling也就是工具调用能力
    """创建支持 Tool Calling 的 Chat 模型。"""
    provider = settings.LLM_PROVIDER.lower()

    if provider == "deepseek":
        if not settings.DEEPSEEK_API_KEY:
            raise ValueError("使用 DeepSeek 时请在 .env 中设置 DEEPSEEK_API_KEY")
        return ChatOpenAI(
            model=settings.LLM_MODEL,
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_BASE_URL,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )

    if provider == "openai":
        if not settings.OPENAI_API_KEY:
            raise ValueError("使用 OpenAI 时请在 .env 中设置 OPENAI_API_KEY")
        return ChatOpenAI(
            model=settings.LLM_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )

    raise ValueError(f"不支持的 LLM_PROVIDER：{provider}，请使用 openai 或 deepseek")


def build_system_message() -> SystemMessage:          #get_system_prompt() 一般不单独在外部调用，而是被包进 SystemMessage 放进 messages 第一条      
    return SystemMessage(content=get_system_prompt())


#ChatOpenAI类实例在这里头的作用其实就是通过绑定工具bind_tools来实现function calling。
#而langchain似乎还有ChatAnthropic、ChatDeepSeek这些能够支持tool calling的模型类，不过我们这里选择了ChatOpenAI来进行实现
#最终可知rag_agent.py就是提供了一个可以支持tool calling的模型类实例，来实现function calling，当然这个类的实例一定要绑定工具bind_tools()后才能实现function calling