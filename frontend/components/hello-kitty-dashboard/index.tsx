"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";
import { defaultTheme, ThemeId } from "@/lib/themes";
import {
  AiAvatarId,
  defaultAiAvatar,
  UserRole,
} from "@/lib/kitty-assets";
import {
  ApiError,
  ChatMode,
  checkAllBackends,
  deleteChatSession,
  getApiBaseUrl,
  pollIndexUntilReady,
  pollTaskUntilDone,
  sendAgentChat,
  sendChat,
  uploadBatch,
} from "@/lib/api";
import {
  appendAgentAssistant,
  createWelcomeMessage,
  mapChatResponse,
} from "@/lib/mappers";
import {
  createLocalSession,
  deleteSession,
  getSessionMessages,
  isLocalSessionId,
  loadSidebarConversations,
  replaceSessionId,
  saveConversationMessages,
  updateConversationTitle,
  upsertSession,
} from "@/lib/hello-kitty-session";
import { Message, Source } from "@/components/rag-dashboard/types";
import { TopHeader } from "./top-header";
import { ConversationSidebar } from "./conversation-sidebar";
import { ChatPanel } from "./chat-panel";
import { SourcesPanel } from "./sources-panel";
import { SourceTextDialog } from "./source-text-dialog";
import { knowledgeBases, PreviewConversation } from "./preview-data";

const STORAGE_KEYS = {
  theme: "hello-kitty-theme",
  aiAvatar: "hello-kitty-ai-avatar",
  userAvatarUrl: "hello-kitty-user-avatar-url",
  role: "hello-kitty-user-role",
  userName: "hello-kitty-user-name",
  kb: "hello-kitty-kb",
  conversation: "hello-kitty-conversation",
  chatMode: "hello-kitty-chat-mode",
};

export function HelloKittyDashboard() {
  const [theme, setTheme] = useState<ThemeId>(defaultTheme);
  const [aiAvatar, setAiAvatar] = useState<AiAvatarId>(defaultAiAvatar);
  const [userAvatarUrl, setUserAvatarUrl] = useState<string | null>(null);
  const [userRole, setUserRole] = useState<UserRole | null>(null);
  const [userName, setUserName] = useState<string | null>(null);
  const [activeKbId, setActiveKbId] = useState(knowledgeBases[0].id);
  const [conversations, setConversations] = useState<PreviewConversation[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(
    null
  );
  const [messages, setMessages] = useState<Message[]>([]);
  const [selectedSourceId, setSelectedSourceId] = useState<string | null>(null);
  const [sourceDialogOpen, setSourceDialogOpen] = useState(false);
  const [sourceDialogTarget, setSourceDialogTarget] = useState<Source | null>(null);
  const [sourceDialogAll, setSourceDialogAll] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [apiHealthy, setApiHealthy] = useState<boolean | null>(null);
  const [backendStatus, setBackendStatus] = useState<{
    rag: boolean;
    agent: boolean;
  } | null>(null);
  const [chatMode, setChatMode] = useState<ChatMode>("agent");
  const [hydrated, setHydrated] = useState(false);
  const prevChatModeRef = useRef<ChatMode | null>(null);
  const messagesRef = useRef<Message[]>([]);
  messagesRef.current = messages;

  const activeKbName =
    knowledgeBases.find((kb) => kb.id === activeKbId)?.name ??
    knowledgeBases[0].name;

  const refreshConversations = useCallback(() => {
    setConversations(loadSidebarConversations());
  }, []);

  const persistCurrentConversation = useCallback(
    (
      sessionId: string | null = activeConversationId,
      messageList: Message[] = messagesRef.current
    ) => {
      if (!sessionId) return false;
      const saved = saveConversationMessages(sessionId, activeKbId, messageList);
      if (saved) refreshConversations();
      return saved;
    },
    [activeConversationId, activeKbId, refreshConversations]
  );

  const loadConversationView = useCallback(
    (conversationId: string | null) => {
      if (!conversationId) {
        setMessages([createWelcomeMessage(activeKbName, chatMode)]);
        setSelectedSourceId(null);
        return;
      }

      const storedMessages = getSessionMessages(conversationId);
      setMessages(
        storedMessages?.length
          ? storedMessages
          : [createWelcomeMessage(activeKbName, chatMode)]
      );
      setSelectedSourceId(null);
    },
    [activeKbName, chatMode]
  );

  useEffect(() => {
    const savedTheme = window.localStorage.getItem(STORAGE_KEYS.theme) as ThemeId | null;
    const savedAiAvatar = window.localStorage.getItem(STORAGE_KEYS.aiAvatar) as AiAvatarId | null;
    const savedUserAvatarUrl = window.localStorage.getItem(STORAGE_KEYS.userAvatarUrl);
    const savedRole = window.localStorage.getItem(STORAGE_KEYS.role) as UserRole | null;
    const savedName = window.localStorage.getItem(STORAGE_KEYS.userName);
    const savedKb = window.localStorage.getItem(STORAGE_KEYS.kb);
    const savedConv = window.localStorage.getItem(STORAGE_KEYS.conversation);
    const savedChatMode = window.localStorage.getItem(STORAGE_KEYS.chatMode) as ChatMode | null;

    if (savedTheme) setTheme(savedTheme);
    if (savedChatMode === "agent" || savedChatMode === "rag") setChatMode(savedChatMode);
    if (savedAiAvatar) setAiAvatar(savedAiAvatar);
    if (savedUserAvatarUrl) setUserAvatarUrl(savedUserAvatarUrl);
    if (savedRole) setUserRole(savedRole);
    if (savedName) setUserName(savedName);
    if (savedKb) setActiveKbId(savedKb);

    const sidebar = loadSidebarConversations();
    setConversations(sidebar);

    const initialConversationId =
      savedConv && sidebar.some((item) => item.id === savedConv)
        ? savedConv
        : sidebar[0]?.id ?? null;

    setActiveConversationId(initialConversationId);
    if (initialConversationId) {
      const storedMessages = getSessionMessages(initialConversationId);
      const kbName =
        knowledgeBases.find((kb) => kb.id === (savedKb ?? knowledgeBases[0].id))
          ?.name ?? knowledgeBases[0].name;
      setMessages(
        storedMessages?.length
          ? storedMessages
          : [createWelcomeMessage(kbName, savedChatMode === "rag" ? "rag" : "agent")]
      );
    } else {
      const kbName =
        knowledgeBases.find((kb) => kb.id === (savedKb ?? knowledgeBases[0].id))
          ?.name ?? knowledgeBases[0].name;
      setMessages([createWelcomeMessage(kbName, savedChatMode === "rag" ? "rag" : "agent")]);
    }

    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    window.localStorage.setItem(STORAGE_KEYS.chatMode, chatMode);
  }, [chatMode, hydrated]);

  useEffect(() => {
    if (!hydrated) return;
    if (prevChatModeRef.current !== null && prevChatModeRef.current !== chatMode) {
      setMessages([createWelcomeMessage(activeKbName, chatMode)]);
      setSelectedSourceId(null);
    }
    prevChatModeRef.current = chatMode;
  }, [chatMode, hydrated, activeKbName]);

  useEffect(() => {
    if (!hydrated) return;
    window.localStorage.setItem(STORAGE_KEYS.theme, theme);
  }, [theme, hydrated]);

  useEffect(() => {
    if (!hydrated) return;
    window.localStorage.setItem(STORAGE_KEYS.aiAvatar, aiAvatar);
  }, [aiAvatar, hydrated]);

  useEffect(() => {
    if (!hydrated) return;
    if (userAvatarUrl) {
      window.localStorage.setItem(STORAGE_KEYS.userAvatarUrl, userAvatarUrl);
    } else {
      window.localStorage.removeItem(STORAGE_KEYS.userAvatarUrl);
    }
  }, [userAvatarUrl, hydrated]);

  useEffect(() => {
    if (!hydrated) return;
    if (userRole) window.localStorage.setItem(STORAGE_KEYS.role, userRole);
    else window.localStorage.removeItem(STORAGE_KEYS.role);
  }, [userRole, hydrated]);

  useEffect(() => {
    if (!hydrated) return;
    if (userName) window.localStorage.setItem(STORAGE_KEYS.userName, userName);
    else window.localStorage.removeItem(STORAGE_KEYS.userName);
  }, [userName, hydrated]);

  useEffect(() => {
    if (!hydrated) return;
    window.localStorage.setItem(STORAGE_KEYS.kb, activeKbId);
  }, [activeKbId, hydrated]);

  useEffect(() => {
    if (!hydrated) return;
    if (activeConversationId) {
      window.localStorage.setItem(STORAGE_KEYS.conversation, activeConversationId);
    } else {
      window.localStorage.removeItem(STORAGE_KEYS.conversation);
    }
  }, [activeConversationId, hydrated]);

  useEffect(() => {
    if (!hydrated || !activeConversationId) return;
    persistCurrentConversation(activeConversationId, messages);
  }, [messages, activeConversationId, hydrated, persistCurrentConversation]);

  useEffect(() => {
    let cancelled = false;

    async function checkHealth() {
      try {
        const result = await checkAllBackends(chatMode);
        if (cancelled) return;
        setBackendStatus(result);
        setApiHealthy(
          chatMode === "agent" ? result.rag && result.agent : result.rag
        );
      } catch {
        if (!cancelled) {
          setBackendStatus({ rag: false, agent: false });
          setApiHealthy(false);
        }
      }
    }

    const defer = window.setTimeout(checkHealth, 1500);
    const timer = window.setInterval(checkHealth, 60000);
    return () => {
      cancelled = true;
      window.clearTimeout(defer);
      window.clearInterval(timer);
    };
  }, [chatMode]);

  const currentSources = useMemo(
    () =>
      messages
        .filter((message) => message.role === "assistant" && message.sources?.length)
        .flatMap((message) => message.sources || []),
    [messages]
  );

  const handleNewConversation = useCallback(() => {
    persistCurrentConversation();
    const session = createLocalSession(activeKbId);
    refreshConversations();
    setActiveConversationId(session.id);
    setMessages([createWelcomeMessage(activeKbName, chatMode)]);
    setSelectedSourceId(null);
  }, [
    activeKbId,
    activeKbName,
    chatMode,
    persistCurrentConversation,
    refreshConversations,
  ]);

  const handleSelectConversation = useCallback(
    (id: string) => {
      if (id !== activeConversationId) {
        persistCurrentConversation();
      }
      setActiveConversationId(id);
      loadConversationView(id);
    },
    [activeConversationId, loadConversationView, persistCurrentConversation]
  );

  const handleRenameConversation = useCallback(
    (id: string, title: string) => {
      updateConversationTitle(id, title);
      refreshConversations();
    },
    [refreshConversations]
  );

  const handleDeleteConversation = useCallback(
    async (id: string) => {
      const confirmed = window.confirm("确定删除该会话？本地聊天记录将被清除。");
      if (!confirmed) return;

      deleteSession(id);
      if (!isLocalSessionId(id)) {
        try {
          await deleteChatSession(id);
        } catch {
          // 本地已删；后端失败不影响前端清理
        }
      }

      const remaining = loadSidebarConversations();
      setConversations(remaining);

      if (activeConversationId === id) {
        const nextId = remaining[0]?.id ?? null;
        setActiveConversationId(nextId);
        loadConversationView(nextId);
      }

      toast.success("会话已删除");
    },
    [activeConversationId, loadConversationView]
  );

  const openSourceDialog = useCallback((source: Source | null, all = false) => {
    setSourceDialogTarget(source);
    setSourceDialogAll(all);
    setSourceDialogOpen(true);
  }, []);

  const handleSendMessage = useCallback(
    async (content: string) => {
      const userMessage: Message = {
        id: `msg-local-${Date.now()}`,
        role: "user",
        content,
        timestamp: new Date().toLocaleTimeString("zh-CN", {
          hour: "2-digit",
          minute: "2-digit",
        }),
      };

      setMessages((prev) => [...prev, userMessage]);
      setIsLoading(true);

      const sessionIdForApi =
        activeConversationId && !isLocalSessionId(activeConversationId)
          ? activeConversationId
          : null;

      try {
        if (chatMode === "agent") {
          const response = await sendAgentChat(content, sessionIdForApi);
          const sessionId = response.session_id;
          const localId = activeConversationId;

          setMessages((prev) => {
            const prior = prev.filter((m) => !m.id.startsWith("msg-welcome-"));
            const nextMessages = appendAgentAssistant(prior, response);

            if (localId && isLocalSessionId(localId)) {
              replaceSessionId(localId, sessionId, {
                knowledgeBaseId: activeKbId,
                messages: nextMessages,
                firstQuestion: content,
              });
            } else {
              upsertSession({
                sessionId,
                knowledgeBaseId: activeKbId,
                messages: nextMessages,
                firstQuestion: content,
              });
            }

            return nextMessages;
          });

          setActiveConversationId(sessionId);
          refreshConversations();
          return;
        }

        const response = await sendChat(content, sessionIdForApi);
        const nextMessages = mapChatResponse(response);
        const sessionId = response.session_id;

        if (activeConversationId && isLocalSessionId(activeConversationId)) {
          replaceSessionId(activeConversationId, sessionId, {
            knowledgeBaseId: activeKbId,
            messages: nextMessages,
            firstQuestion: content,
          });
        } else {
          upsertSession({
            sessionId,
            knowledgeBaseId: activeKbId,
            messages: nextMessages,
            firstQuestion: content,
          });
        }

        setActiveConversationId(sessionId);
        setMessages(nextMessages);
        refreshConversations();
      } catch (error) {
        const detail =
          error instanceof ApiError
            ? error.message
            : error instanceof Error
              ? error.message
              : "未知错误";

        const backendHint =
          chatMode === "agent"
            ? "请确认 RAG(:8001) 与 Agent(:8000) 均已启动，Next.js 代理配置正确，且已上传文档、Celery Worker 与 Redis 正常运行。"
            : "请确认 RAG 服务(:8001) 已启动，且已上传文档、Celery Worker 与 Redis 正常运行。";

        setMessages((prev) => {
          const nextMessages = [
            ...prev,
            {
              id: `msg-error-${Date.now()}`,
              role: "assistant" as const,
              content: `请求失败：${detail}\n\n${backendHint}\n代理入口：${getApiBaseUrl()}`,
              timestamp: new Date().toLocaleTimeString("zh-CN", {
                hour: "2-digit",
                minute: "2-digit",
              }),
            },
          ];

          if (activeConversationId) {
            saveConversationMessages(
              activeConversationId,
              activeKbId,
              nextMessages
            );
            refreshConversations();
          }

          return nextMessages;
        });
        toast.error("发送失败", { description: detail });
      } finally {
        setIsLoading(false);
      }
    },
    [activeConversationId, activeKbId, chatMode, refreshConversations]
  );

  const handleUploadFiles = useCallback(async (files: File[]) => {
    if (!files.length) return;

    setIsUploading(true);
    toast.message(`正在上传 ${files.length} 个文件...`);

    try {
      const response = await uploadBatch(files);

      for (const item of response.tasks) {
        if (item.status === "failed" || !item.task_id) {
          toast.error(`${item.filename} 上传失败`, {
            description: item.error || "未能创建入库任务",
          });
          continue;
        }

        toast.message(`${item.filename} 已入队，正在处理...`);

        const finalTask = await pollTaskUntilDone(item.task_id, (task) => {
          if (task.status === "processing") {
            toast.message(`${item.filename} 正在解析入库...`);
          }
        });

        if (finalTask.status === "success") {
          toast.message(`${item.filename} 向量索引同步中...`);
          await pollIndexUntilReady((status) => {
            if (status.index_status === "indexing") {
              toast.message(`${item.filename} 索引构建中...`);
            }
          });
          toast.success(`${item.filename} 索引完成，可以提问`, {
            description: `共 ${finalTask.num_chunks} 个文本块`,
          });
        } else {
          toast.error(`${item.filename} 入库失败`, {
            description: finalTask.error_message || "处理失败",
          });
        }
      }
    } catch (error) {
      const detail =
        error instanceof ApiError
          ? error.message
          : error instanceof Error
            ? error.message
            : "未知错误";
      toast.error("上传失败", { description: detail });
    } finally {
      setIsUploading(false);
    }
  }, []);

  const handleSelectSource = useCallback((source: Source) => {
    setSelectedSourceId(source.id);
  }, []);

  const canUpload = userRole === "admin" || userRole === "editor";

  return (
    <div
      data-theme={theme}
      className="flex h-screen flex-col overflow-hidden"
      style={{ background: "var(--hk-page)", color: "var(--hk-text)" }}
    >
      <TopHeader
        theme={theme}
        onThemeChange={setTheme}
        aiAvatar={aiAvatar}
        onAiAvatarChange={setAiAvatar}
        userAvatarUrl={userAvatarUrl}
        onUserAvatarUrlChange={setUserAvatarUrl}
        activeKbId={activeKbId}
        onKbChange={setActiveKbId}
        userRole={userRole}
        userName={userName}
        apiHealthy={apiHealthy}
        backendStatus={backendStatus}
        chatMode={chatMode}
        onChatModeChange={setChatMode}
        onLogin={(role, name) => {
          setUserRole(role);
          setUserName(name);
        }}
        onLogout={() => {
          setUserRole(null);
          setUserName(null);
        }}
      />

      <div className="flex min-h-0 flex-1 gap-2 p-2">
        <ConversationSidebar
          conversations={conversations}
          activeId={activeConversationId ?? ""}
          onSelect={handleSelectConversation}
          onNew={handleNewConversation}
          onRename={handleRenameConversation}
          onDelete={handleDeleteConversation}
          userAvatarUrl={userAvatarUrl}
          userName={userName}
          userRole={userRole}
        />
        <div
          className="flex min-w-0 flex-1 flex-col overflow-hidden rounded-[20px]"
          style={{ border: "var(--hk-column-border)" }}
        >
          <ChatPanel
            aiAvatar={aiAvatar}
            userAvatarUrl={userAvatarUrl}
            messages={messages}
            onSendMessage={handleSendMessage}
            onUploadFiles={handleUploadFiles}
            onSelectSource={handleSelectSource}
            selectedSourceId={selectedSourceId}
            canUpload={canUpload}
            isLoading={isLoading}
            isUploading={isUploading}
          />
        </div>
        <SourcesPanel
          sources={currentSources}
          selectedId={selectedSourceId}
          onSelect={setSelectedSourceId}
          onViewSource={(source) => openSourceDialog(source, false)}
          onViewAllSources={() => openSourceDialog(null, true)}
        />
      </div>

      <SourceTextDialog
        open={sourceDialogOpen}
        onOpenChange={setSourceDialogOpen}
        sources={currentSources}
        activeSource={sourceDialogAll ? null : sourceDialogTarget}
      />
    </div>
  );
}
