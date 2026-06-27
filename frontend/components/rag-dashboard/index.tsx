"use client";

import { useState, useCallback, useEffect } from "react";
import { toast } from "sonner";
import { TopHeader } from "./top-header";
import { ConversationSidebar } from "./conversation-sidebar";
import { ChatArea } from "./chat-area";
import { SourcesPanel } from "./sources-panel";
import { knowledgeBases } from "./mock-data";
import { Conversation, KnowledgeBase, Message, Source } from "./types";
import {
  ResizableHandle,
  ResizablePanel,
  ResizablePanelGroup,
} from "@/components/ui/resizable";
import {
  ApiError,
  getApiBaseUrl,
  healthCheck,
  pollTaskUntilDone,
  sendChat,
  uploadBatch,
} from "@/lib/api";
import {
  createWelcomeMessage,
  mapChatResponse,
} from "@/lib/mappers";
import {
  deleteConversation,
  getConversationMessages,
  loadConversations,
  upsertConversation,
} from "@/lib/session-storage";

export function RAGDashboard() {
  const [activeKnowledgeBase, setActiveKnowledgeBase] = useState<KnowledgeBase>(
    knowledgeBases[0]
  );
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<
    string | null
  >(null);
  const [messages, setMessages] = useState<Message[]>([
    createWelcomeMessage(knowledgeBases[0].name),
  ]);
  const [selectedSourceId, setSelectedSourceId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [apiHealthy, setApiHealthy] = useState<boolean | null>(null);

  const refreshConversations = useCallback(() => {
    setConversations(loadConversations());
  }, []);

  useEffect(() => {
    refreshConversations();
  }, [refreshConversations]);

  useEffect(() => {
    let cancelled = false;

    async function checkHealth() {
      try {
        const result = await healthCheck();
        if (!cancelled) {
          setApiHealthy(result.status === "ok");
        }
      } catch {
        if (!cancelled) {
          setApiHealthy(false);
        }
      }
    }

    checkHealth();
    const timer = window.setInterval(checkHealth, 30000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, []);

  const currentSources = messages
    .filter((message) => message.role === "assistant" && message.sources)
    .flatMap((message) => message.sources || []);

  const handleSelectKnowledgeBase = useCallback((kb: KnowledgeBase) => {
    setActiveKnowledgeBase(kb);
    setActiveConversationId(null);
    setMessages([createWelcomeMessage(kb.name)]);
    setSelectedSourceId(null);
  }, []);

  const handleNewConversation = useCallback(() => {
    setActiveConversationId(null);
    setMessages([createWelcomeMessage(activeKnowledgeBase.name)]);
    setSelectedSourceId(null);
  }, [activeKnowledgeBase]);

  const handleSelectConversation = useCallback(
    (conversationId: string) => {
      const storedMessages = getConversationMessages(conversationId);
      setActiveConversationId(conversationId);
      setMessages(
        storedMessages?.length
          ? storedMessages
          : [createWelcomeMessage(activeKnowledgeBase.name)]
      );
      setSelectedSourceId(null);
    },
    [activeKnowledgeBase.name]
  );

  const handleDeleteConversation = useCallback(
    (conversationId: string) => {
      deleteConversation(conversationId);
      refreshConversations();
      if (activeConversationId === conversationId) {
        handleNewConversation();
      }
      toast.success("对话已删除");
    },
    [activeConversationId, handleNewConversation, refreshConversations]
  );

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

      try {
        const response = await sendChat(content, activeConversationId);
        const nextMessages = mapChatResponse(response);
        const sessionId = response.session_id;

        setActiveConversationId(sessionId);
        setMessages(nextMessages);
        upsertConversation({
          sessionId,
          knowledgeBaseId: activeKnowledgeBase.id,
          messages: nextMessages,
          firstQuestion: content,
        });
        refreshConversations();
      } catch (error) {
        const detail =
          error instanceof ApiError
            ? error.message
            : error instanceof Error
              ? error.message
              : "未知错误";

        setMessages((prev) => [
          ...prev,
          {
            id: `msg-error-${Date.now()}`,
            role: "assistant",
            content: `请求失败：${detail}\n\n请确认后端已启动（${getApiBaseUrl()}），且已上传文档、Celery Worker 与 Redis 正常运行。`,
            timestamp: new Date().toLocaleTimeString("zh-CN", {
              hour: "2-digit",
              minute: "2-digit",
            }),
          },
        ]);
        toast.error("发送失败", { description: detail });
      } finally {
        setIsLoading(false);
      }
    },
    [activeConversationId, activeKnowledgeBase.id, refreshConversations]
  );

  const handleUploadFiles = useCallback(
    async (files: File[]) => {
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

          const taskId = item.task_id;
          toast.message(`${item.filename} 已入队，正在处理...`);

          const finalTask = await pollTaskUntilDone(taskId, (task) => {
            if (task.status === "processing") {
              toast.message(`${item.filename} 正在解析入库...`);
            }
          });

          if (finalTask.status === "success") {
            toast.success(`${item.filename} 入库成功`, {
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
    },
    []
  );

  const handleSelectSource = useCallback((source: Source | null) => {
    setSelectedSourceId(source?.id || null);
  }, []);

  return (
    <div className="h-screen flex flex-col overflow-hidden">
      <TopHeader
        knowledgeBases={knowledgeBases}
        activeKnowledgeBase={activeKnowledgeBase}
        onSelectKnowledgeBase={handleSelectKnowledgeBase}
        apiHealthy={apiHealthy}
      />

      <div className="flex-1 overflow-hidden">
        <ResizablePanelGroup direction="horizontal" className="h-full">
          <ResizablePanel defaultSize={20} minSize={15} maxSize={30}>
            <ConversationSidebar
              conversations={conversations}
              activeConversationId={activeConversationId}
              onSelectConversation={handleSelectConversation}
              onNewConversation={handleNewConversation}
              onDeleteConversation={handleDeleteConversation}
              apiHealthy={apiHealthy}
            />
          </ResizablePanel>

          <ResizableHandle withHandle />

          <ResizablePanel defaultSize={55} minSize={40}>
            <ChatArea
              messages={messages}
              onSendMessage={handleSendMessage}
              onUploadFiles={handleUploadFiles}
              onSelectSource={(source) => handleSelectSource(source)}
              selectedSourceId={selectedSourceId}
              isLoading={isLoading}
              isUploading={isUploading}
            />
          </ResizablePanel>

          <ResizableHandle withHandle />

          <ResizablePanel defaultSize={25} minSize={20} maxSize={35}>
            <SourcesPanel
              sources={currentSources}
              selectedSourceId={selectedSourceId}
              onSelectSource={handleSelectSource}
            />
          </ResizablePanel>
        </ResizablePanelGroup>
      </div>
    </div>
  );
}
