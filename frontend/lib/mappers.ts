import { Message, Source } from "@/components/rag-dashboard/types";
import { AgentChatResponseDto, ChatMessageDto, ChatResponseDto, ChatSourceDto } from "./api";

export function formatTime(dateStr?: string): string {
  const date = dateStr ? new Date(dateStr) : new Date();
  return date.toLocaleTimeString("zh-CN", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatRelativeTime(dateStr?: string): string {
  if (!dateStr) return "刚刚";
  const date = new Date(dateStr);
  const diffMs = Date.now() - date.getTime();
  const minutes = Math.floor(diffMs / 60000);
  if (minutes < 1) return "刚刚";
  if (minutes < 60) return `${minutes} 分钟前`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours} 小时前`;
  const days = Math.floor(hours / 24);
  return days === 1 ? "昨天" : `${days} 天前`;
}

export function mapSource(source: ChatSourceDto, index: number): Source {
  const preview =
    source.text.length > 120 ? `${source.text.slice(0, 120)}...` : source.text;

  return {
    id: `src-${index}-${source.filename}-${source.chunk_index}`,
    title: `${source.filename} · 片段 ${source.chunk_index + 1}`,
    content: source.text,
    documentName: source.filename,
    relevanceScore: source.score,
    highlightedText: preview,
  };
}

export function mapChatResponse(response: ChatResponseDto): Message[] {
  const sources = response.sources.map(mapSource);
  let lastAssistantIndex = -1;

  for (let i = response.history.length - 1; i >= 0; i -= 1) {
    if (response.history[i].role === "assistant") {
      lastAssistantIndex = i;
      break;
    }
  }

  return response.history.map((item: ChatMessageDto, index: number) => ({
    id: `msg-${item.id}`,
    role: item.role,
    content: item.content,
    timestamp: formatTime(item.created_at),
    sources:
      item.role === "assistant" && index === lastAssistantIndex && sources.length
        ? sources
        : undefined,
  }));
}

export function createWelcomeMessage(
  knowledgeBaseName: string,
  mode: "agent" | "rag" = "agent"
): Message {
  if (mode === "agent") {
    return {
      id: `msg-welcome-${Date.now()}`,
      role: "assistant",
      content: `您好！我是 LangGraph Agent 助手（知识库：「${knowledgeBaseName}」）。\n\n我会自动决定是否检索知识库、读取文件或查询数据库。请先上传文档（回形针），再提问。`,
      timestamp: formatTime(),
    };
  }
  return {
    id: `msg-welcome-${Date.now()}`,
    role: "assistant",
    content: `您好！我是 RAG 智能知识库助手。当前知识库：「${knowledgeBaseName}」。\n\n您可以点击输入框旁的回形针上传 PDF / Word / PPT / 图片 / TXT，入库后即可提问。`,
    timestamp: formatTime(),
  };
}

export function appendAgentAssistant(
  prior: Message[],
  response: AgentChatResponseDto
): Message[] {
  let answer = response.answer;
  if (response.tools_used?.length) {
    answer += `\n\n🛠 使用工具：${response.tools_used.join("、")}`;
  }

  const assistantMessage: Message = {
    id: `msg-assistant-${Date.now()}`,
    role: "assistant",
    content: answer,
    timestamp: formatTime(),
  };

  return [...prior, assistantMessage];
}

/** @deprecated use appendAgentAssistant when user message is already in prior */
export function appendAgentTurn(
  prior: Message[],
  userContent: string,
  response: AgentChatResponseDto
): Message[] {
  const userMessage: Message = {
    id: `msg-user-${Date.now()}`,
    role: "user",
    content: userContent,
    timestamp: formatTime(),
  };

  let answer = response.answer;
  if (response.tools_used?.length) {
    answer += `\n\n🛠 使用工具：${response.tools_used.join("、")}`;
  }

  const assistantMessage: Message = {
    id: `msg-assistant-${Date.now()}`,
    role: "assistant",
    content: answer,
    timestamp: formatTime(),
  };

  return [...prior.filter((m) => !m.id.startsWith("msg-welcome-")), userMessage, assistantMessage];
}
