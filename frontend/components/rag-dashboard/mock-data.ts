import { KnowledgeBase } from "./types";

/** 后端当前只有一个 ChromaDB 集合，UI 保留知识库选择器但仅展示默认库。 */
export const defaultKnowledgeBase: KnowledgeBase = {
  id: "default",
  name: "企业知识库",
  description: "上传文档后自动切分、向量化并写入 ChromaDB，可用于 RAG 问答",
  documentCount: 0,
  lastUpdated: "实时同步",
  icon: "📚",
};

export const knowledgeBases: KnowledgeBase[] = [defaultKnowledgeBase];
