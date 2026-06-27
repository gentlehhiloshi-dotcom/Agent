"use client";

import { useEffect, useRef, useState } from "react";
import { Copy, Loader2, Paperclip, Send } from "lucide-react";
import { toast } from "sonner";
import { AiAvatarId } from "@/lib/kitty-assets";
import { AiAvatar, KittyGridIcon, UserAvatar } from "./kitty-icon";
import { Message, Source } from "@/components/rag-dashboard/types";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

const actionSeeds = ["action-copy", "action-like", "action-dislike", "action-refresh"];

const ACCEPTED_FILE_TYPES =
  ".pdf,.docx,.pptx,.txt,.png,.jpg,.jpeg,.webp,.bmp,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,application/vnd.openxmlformats-officedocument.presentationml.presentation,text/plain,image/*";

interface ChatPanelProps {
  aiAvatar: AiAvatarId;
  userAvatarUrl: string | null;
  messages: Message[];
  onSendMessage: (content: string) => void;
  onUploadFiles: (files: File[]) => void;
  onSelectSource: (source: Source) => void;
  selectedSourceId: string | null;
  canUpload: boolean;
  isLoading?: boolean;
  isUploading?: boolean;
}

export function ChatPanel({
  aiAvatar,
  userAvatarUrl,
  messages,
  onSendMessage,
  onUploadFiles,
  onSelectSource,
  selectedSourceId,
  canUpload,
  isLoading = false,
  isUploading = false,
}: ChatPanelProps) {
  const [input, setInput] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  const handleSend = () => {
    const text = input.trim();
    if (!text || isLoading || isUploading) return;
    onSendMessage(text);
    setInput("");
  };

  const handleCopy = async (content: string) => {
    try {
      await navigator.clipboard.writeText(content);
      toast.success("已复制到剪贴板");
    } catch {
      toast.error("复制失败");
    }
  };

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(event.target.files ?? []);
    event.target.value = "";
    if (files.length) onUploadFiles(files);
  };

  return (
    <section className="flex min-h-0 flex-1 flex-col overflow-hidden">
      <div
        className="relative flex min-h-0 flex-1 flex-col overflow-hidden"
        style={{ background: "var(--hk-panel)" }}
      >
        <div
          className="absolute inset-0 bg-cover bg-center opacity-25"
          style={{ backgroundImage: "url(/themes/hello-kitty-pattern.png)" }}
        />
        <div
          className="absolute inset-0"
          style={{ background: "var(--hk-chat-overlay)" }}
        />

        <div className="relative z-10 flex-1 space-y-5 overflow-y-auto p-5">
          {messages.map((message) => (
            <div
              key={message.id}
              className={cn(
                "flex items-end gap-3",
                message.role === "user" ? "justify-end" : "justify-start"
              )}
            >
              {message.role === "assistant" && (
                <AiAvatar avatarId={aiAvatar} className="h-14 w-14" />
              )}

              <div className="flex max-w-[78%] flex-col gap-2">
                <div
                  className={cn(
                    "rounded-[22px] px-4 py-3 text-sm font-medium leading-relaxed shadow-md",
                    message.role === "user" ? "text-white" : "border"
                  )}
                  style={{
                    background:
                      message.role === "user"
                        ? "var(--hk-user-bubble)"
                        : "var(--hk-bot-bubble)",
                    color:
                      message.role === "user" ? "#fff" : "var(--hk-bot-text)",
                    borderColor:
                      message.role === "assistant" ? "var(--hk-border)" : undefined,
                  }}
                >
                  <div className="whitespace-pre-wrap">{message.content}</div>
                </div>

                {message.role === "assistant" && (
                  <>
                    <div className="flex items-center gap-1">
                      <Button
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8 p-0"
                        onClick={() => handleCopy(message.content)}
                        title="复制"
                      >
                        <Copy className="h-4 w-4 text-[var(--hk-text-muted)]" />
                      </Button>
                      {actionSeeds.slice(1).map((seed) => (
                        <Button
                          key={seed}
                          variant="ghost"
                          size="icon"
                          className="h-8 w-8 p-0"
                        >
                          <KittyGridIcon seed={seed} className="h-7 w-7" />
                        </Button>
                      ))}
                    </div>
                    {message.sources && message.sources.length > 0 && (
                      <div className="flex flex-wrap gap-2">
                        {message.sources.map((source, idx) => (
                          <Badge
                            key={source.id}
                            variant="outline"
                            className={cn(
                              "cursor-pointer gap-1 text-[10px]",
                              selectedSourceId === source.id && "ring-1"
                            )}
                            style={{
                              borderColor: "var(--hk-primary)",
                              color: "var(--hk-primary)",
                              ringColor: "var(--hk-primary)",
                            }}
                            onClick={() => onSelectSource(source)}
                          >
                            <KittyGridIcon
                              seed={`tag-${source.id}`}
                              className="h-4 w-4"
                            />
                            [{idx + 1}] {source.title}
                          </Badge>
                        ))}
                      </div>
                    )}
                  </>
                )}
              </div>

              {message.role === "user" && (
                <UserAvatar src={userAvatarUrl} className="h-11 w-11" />
              )}
            </div>
          ))}

          {isLoading && (
            <div className="flex items-end gap-3">
              <AiAvatar avatarId={aiAvatar} className="h-14 w-14" />
              <div
                className="flex items-center gap-2 rounded-[22px] border px-4 py-3 text-sm shadow-md"
                style={{
                  background: "var(--hk-bot-bubble)",
                  borderColor: "var(--hk-border)",
                  color: "var(--hk-bot-text)",
                }}
              >
                <Loader2 className="h-4 w-4 animate-spin" />
                正在思考...
              </div>
            </div>
          )}

          <div ref={bottomRef} />
        </div>

        <div
          className="relative z-10 border-t p-4"
          style={{
            borderColor: "var(--hk-border)",
            background: "color-mix(in srgb, var(--hk-panel) 90%, transparent)",
          }}
        >
          <div
            className="flex items-center gap-2 rounded-2xl border-2 px-3 py-2 shadow-sm"
            style={{
              borderColor: "var(--hk-primary)",
              background: "var(--hk-panel-2)",
            }}
          >
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept={ACCEPTED_FILE_TYPES}
              className="hidden"
              onChange={handleFileChange}
            />
            <Button
              variant="ghost"
              size="icon"
              disabled={!canUpload || isUploading || isLoading}
              className="h-10 w-10 text-[var(--hk-primary)]"
              title={canUpload ? "上传文档" : "请使用管理员或编辑者账号登录后上传"}
              onClick={() => fileInputRef.current?.click()}
            >
              {isUploading ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Paperclip className="h-4 w-4" />
              )}
            </Button>
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleSend()}
              placeholder="输入问题，按 Enter 发送..."
              disabled={isLoading || isUploading}
              className="min-w-0 flex-1 bg-transparent text-sm text-[var(--hk-text)] outline-none placeholder:text-[var(--hk-text-muted)] disabled:opacity-60"
            />
            <Button
              onClick={handleSend}
              size="icon"
              disabled={!input.trim() || isLoading || isUploading}
              className="h-11 w-11 rounded-2xl text-white shadow disabled:opacity-50"
              style={{ background: "var(--hk-primary)" }}
            >
              {isLoading ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Send className="h-4 w-4" />
              )}
            </Button>
          </div>
        </div>
      </div>
    </section>
  );
}
