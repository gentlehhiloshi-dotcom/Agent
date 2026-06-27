import { Conversation, Message } from "@/components/rag-dashboard/types";
import { formatRelativeTime } from "./mappers";

const STORAGE_KEY = "rag_conversations_v1";

export interface StoredConversation {
  id: string;
  title: string;
  preview: string;
  timestamp: string;
  messageCount: number;
  knowledgeBaseId: string;
  updatedAt: string;
  messages: Message[];
}

function readAll(): StoredConversation[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as StoredConversation[];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function writeAll(conversations: StoredConversation[]): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations));
}

export function loadConversations(): Conversation[] {
  return readAll()
    .sort(
      (a, b) =>
        new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()
    )
    .map((item) => ({
      id: item.id,
      title: item.title,
      preview: item.preview,
      timestamp: item.timestamp,
      messageCount: item.messageCount,
      knowledgeBaseId: item.knowledgeBaseId,
    }));
}

export function getConversationMessages(sessionId: string): Message[] | null {
  const found = readAll().find((item) => item.id === sessionId);
  return found?.messages ?? null;
}

export function upsertConversation(input: {
  sessionId: string;
  knowledgeBaseId: string;
  messages: Message[];
  firstQuestion?: string;
}): void {
  const all = readAll();
  const existing = all.find((item) => item.id === input.sessionId);
  const firstUserMessage = input.messages.find((item) => item.role === "user");
  const lastMessage = input.messages[input.messages.length - 1];
  const titleSource =
    input.firstQuestion ||
    firstUserMessage?.content ||
    existing?.title ||
    "新对话";
  const previewSource = lastMessage?.content || existing?.preview || "暂无消息";
  const updatedAt = new Date().toISOString();

  const next: StoredConversation = {
    id: input.sessionId,
    title: titleSource.slice(0, 24),
    preview: previewSource.slice(0, 60),
    timestamp: formatRelativeTime(updatedAt),
    messageCount: input.messages.length,
    knowledgeBaseId: input.knowledgeBaseId,
    updatedAt,
    messages: input.messages,
  };

  const others = all.filter((item) => item.id !== input.sessionId);
  writeAll([next, ...others]);
}

export function deleteConversation(sessionId: string): void {
  writeAll(readAll().filter((item) => item.id !== sessionId));
}
