"""
Prompt 组装服务。

将检索到的 chunk 与用户问题组合为标准 RAG Prompt，供 LLM 生成答案。
"""

from rag_toolkit.types import RetrievedChunk

# 标准 RAG 系统提示模板
_RAG_SYSTEM_INSTRUCTION = """你是一个企业级知识库问答助手。请遵循以下规则：

1. 优先使用【参考资料】：对于知识性问题（如概念、操作步骤），必须严格基于【参考资料】回答，不得编造。
2. 可使用【历史对话】：当用户的问题涉及指代、追问、纠错或要求回忆之前的内容时，可结合【历史对话】理解意图。
3. 禁止使用外部知识：不要使用你自身训练数据中未出现在【参考资料】或【历史对话】里的信息。
4. 无法回答时：若参考资料和历史对话均不足以回答问题，回复「根据现有资料，无法回答该问题。」
5. 存在性提问（用户问「有没有/是否存在某资料」）：若【参考资料】来自文件名与问题主题一致的文档，应明确回答「有」，并简要说明文件名或内容要点；不要因片段正文未出现问句原词而否认资料存在。
6.回答简洁、准确，必要时可分点说明。

注意：不要提及“参考资料”或“历史对话”这些词，直接给出答案。

"""


class PromptService:
    """RAG Prompt 构建。"""

    def build_rag_prompt(
        self,
        question: str,
        chunks: list[RetrievedChunk],
        history_context: str = "",
    ) -> str:
        """
        将检索结果、历史对话与用户问题拼接为完整 Prompt。

        Args:
            question: 用户原始问题
            chunks: 检索到的相关文本块
            history_context: 【阶段四】多轮对话历史文本（可为空）

        Returns:
            发送给 LLM 的完整提示文本
        """
        context_block = self._format_context(chunks)
        parts = [f"{_RAG_SYSTEM_INSTRUCTION}\n"]

        if history_context.strip():
            parts.append(f"【历史对话】\n{history_context.strip()}\n")

        parts.append(f"【参考资料】\n{context_block}\n")
        parts.append(f"【用户问题】\n{question.strip()}\n")
        parts.append("【请作答】")
        return "\n".join(parts)

    @staticmethod
    def _format_context(chunks: list[RetrievedChunk]) -> str:
        """将多个 chunk 格式化为带编号的参考资料块。"""
        if not chunks:
            return "（无相关资料）"

        parts: list[str] = []
        for i, chunk in enumerate(chunks, start=1):
            parts.append(
                f"[{i}] 来源：{chunk.filename}（块序号 {chunk.chunk_index}，相关度 {chunk.score}）\n"
                f"{chunk.text}"
            )
        return "\n\n".join(parts)
