import { Message } from "@/components/rag-dashboard/types";
import { PreviewConversation } from "@/components/hello-kitty-dashboard/preview-data";
import { formatRelativeTime } from "./mappers";

const STORAGE_KEY = "hello_kitty_sessions_v1";

export interface StoredHelloKittySession {
  id: string;
  title: string;
  preview: string;
  timestamp: string;
  messageCount: number;
  knowledgeBaseId: string;
  updatedAt: string;
  messages: Message[];
  isLocal?: boolean;
}

function readAll(): StoredHelloKittySession[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as StoredHelloKittySession[];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function writeAll(sessions: StoredHelloKittySession[]): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions));
}

function messagesEqual(a: Message[], b: Message[]): boolean {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i += 1) {
    const left = a[i];
    const right = b[i];
    if (
      left.id !== right.id ||
      left.role !== right.role ||
      left.content !== right.content
    ) {
      return false;
    }
  }
  return true;
}

export function isLocalSessionId(id: string): boolean {
  return id.startsWith("local-");
}

export function loadSidebarConversations(): PreviewConversation[] {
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
    }));
}

export function getSessionMessages(sessionId: string): Message[] | null {
  const found = readAll().find((item) => item.id === sessionId);
  return found?.messages ?? null;
}

export function getSession(sessionId: string): StoredHelloKittySession | null {
  return readAll().find((item) => item.id === sessionId) ?? null;
}

export function createLocalSession(knowledgeBaseId: string): StoredHelloKittySession {
  const updatedAt = new Date().toISOString();
  const session: StoredHelloKittySession = {
    id: `local-${Date.now()}`,
    title: "新对话",
    preview: "开始新的提问...",
    timestamp: "刚刚",
    messageCount: 0,
    knowledgeBaseId,
    updatedAt,
    messages: [],
    isLocal: true,
  };

  writeAll([session, ...readAll()]);
  return session;
}

/** 去掉欢迎语后写入 localStorage；无实质消息时不写。 */
export function saveConversationMessages(
  sessionId: string,
  knowledgeBaseId: string,
  messageList: Message[]
): boolean {
  const persistable = messageList.filter(
    (message) => !message.id.startsWith("msg-welcome-")
  );
  if (persistable.length === 0) return false;

  const existing = getSession(sessionId);
  if (existing && messagesEqual(existing.messages, persistable)) {
    return false;
  }

  upsertSession({
    sessionId,
    knowledgeBaseId,
    messages: persistable,
    isLocal: isLocalSessionId(sessionId),
  });
  return true;
}

export function upsertSession(input: {
  sessionId: string;
  knowledgeBaseId: string;
  messages: Message[];
  firstQuestion?: string;
  title?: string;
  isLocal?: boolean;
}): void {
  const all = readAll();
  const existing = all.find((item) => item.id === input.sessionId);
  const firstUserMessage = input.messages.find((item) => item.role === "user");
  const lastMessage = input.messages[input.messages.length - 1];
  const titleSource =
    input.title ||
    input.firstQuestion ||
    firstUserMessage?.content ||
    existing?.title ||
    "新对话";
  const previewSource = lastMessage?.content || existing?.preview || "暂无消息";
  const updatedAt = new Date().toISOString();

  const next: StoredHelloKittySession = {
    id: input.sessionId,
    title: titleSource.slice(0, 24),
    preview: previewSource.slice(0, 60),
    timestamp: formatRelativeTime(updatedAt),
    messageCount: input.messages.length,
    knowledgeBaseId: input.knowledgeBaseId,
    updatedAt,
    messages: input.messages,
    isLocal: input.isLocal,
  };

  const others = all.filter((item) => item.id !== input.sessionId);
  writeAll([next, ...others]);
}

export function replaceSessionId(
  localId: string,
  sessionId: string,
  input: {
    knowledgeBaseId: string;
    messages: Message[];
    firstQuestion?: string;
  }
): void {
  const all = readAll();
  const existing = all.find((item) => item.id === localId);
  const others = all.filter((item) => item.id !== localId);

  const firstUserMessage = input.messages.find((item) => item.role === "user");
  const lastMessage = input.messages[input.messages.length - 1];
  const titleSource =
    existing?.title && existing.title !== "新对话"
      ? existing.title
      : input.firstQuestion ||
        firstUserMessage?.content ||
        "新对话";
  const updatedAt = new Date().toISOString();

  const next: StoredHelloKittySession = {
    id: sessionId,
    title: titleSource.slice(0, 24),
    preview: (lastMessage?.content || "暂无消息").slice(0, 60),
    timestamp: formatRelativeTime(updatedAt),
    messageCount: input.messages.length,
    knowledgeBaseId: input.knowledgeBaseId,
    updatedAt,
    messages: input.messages,
  };

  writeAll([next, ...others]);
}

export function updateConversationTitle(sessionId: string, title: string): void {
  const all = readAll();
  const found = all.find((item) => item.id === sessionId);
  if (!found) return;
  found.title = title.trim().slice(0, 48) || found.title;
  writeAll(all);
}

export function deleteSession(sessionId: string): void {
  writeAll(readAll().filter((item) => item.id !== sessionId));
}
