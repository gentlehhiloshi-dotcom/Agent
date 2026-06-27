"""
LLM 调用服务。

支持 OpenAI 与 DeepSeek（OpenAI 兼容接口），通过环境变量管理 API Key 与模型。
"""

import logging

import rag_toolkit.config.settings as settings

logger = logging.getLogger(__name__)


class OpenAILLMBackend:
    """OpenAI Chat Completions API。"""

    def __init__(self) -> None:
        if not settings.OPENAI_API_KEY:
            raise ValueError("使用 OpenAI LLM 时请在 .env 中设置 OPENAI_API_KEY")
        from openai import OpenAI

        self._client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self._model = settings.LLM_MODEL

    def generate(self, prompt: str) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": "user", "content": prompt}],
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )
        return (response.choices[0].message.content or "").strip()


class DeepSeekLLMBackend:
    """DeepSeek API（OpenAI 兼容）。"""

    def __init__(self) -> None:
        if not settings.DEEPSEEK_API_KEY:
            raise ValueError("使用 DeepSeek 时请在 .env 中设置 DEEPSEEK_API_KEY")
        from openai import OpenAI

        self._client = OpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_BASE_URL,
        )
        self._model = settings.LLM_MODEL

    def generate(self, prompt: str) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": "user", "content": prompt}],
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )
        return (response.choices[0].message.content or "").strip()


class LLMService:
    """LLM 统一调用入口（进程内单例）。"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._backend = self._create_backend()
        self._initialized = True
        logger.info("LLM 服务就绪：provider=%s, model=%s", settings.LLM_PROVIDER, settings.LLM_MODEL)

    def _create_backend(self):
        provider = settings.LLM_PROVIDER.lower()
        if provider == "deepseek":
            return DeepSeekLLMBackend()
        if provider == "openai":
            return OpenAILLMBackend()
        raise ValueError(f"不支持的 LLM_PROVIDER：{provider}，请使用 openai 或 deepseek")

    def generate_answer(self, prompt: str) -> str:
        """
        根据 RAG Prompt 生成最终答案。

        Args:
            prompt: PromptService 组装后的完整提示

        Returns:
            LLM 生成的回答文本
        """
        logger.info("调用 LLM 生成回答，Prompt 长度：%d", len(prompt))
        answer = self._backend.generate(prompt)
        logger.info("LLM 回答完成，长度：%d", len(answer))
        return answer
