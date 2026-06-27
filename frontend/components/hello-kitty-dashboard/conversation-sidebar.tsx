"use client";

import { useRef, useState } from "react";
import { Pencil, Search, Trash2 } from "lucide-react";
import { PreviewConversation } from "./preview-data";
import { KittyGridIcon, UserAvatar } from "./kitty-icon";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

interface ConversationSidebarProps {
  conversations: PreviewConversation[];
  activeId: string;
  onSelect: (id: string) => void;
  onNew: () => void;
  onRename: (id: string, title: string) => void;
  onDelete: (id: string) => void;
  userAvatarUrl: string | null;
  userName: string | null;
  userRole: string | null;
}

export function ConversationSidebar({
  conversations,
  activeId,
  onSelect,
  onNew,
  onRename,
  onDelete,
  userAvatarUrl,
  userName,
  userRole,
}: ConversationSidebarProps) {
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [renameValue, setRenameValue] = useState("");
  const renameInputRef = useRef<HTMLInputElement>(null);

  const roleLabel =
    userRole === "admin"
      ? "管理员"
      : userRole === "editor"
        ? "编辑者"
        : userRole === "viewer"
          ? "访客"
          : "未登录";

  const startRename = (conv: PreviewConversation) => {
    setRenamingId(conv.id);
    setRenameValue(conv.title);
    requestAnimationFrame(() => renameInputRef.current?.select());
  };

  const commitRename = () => {
    if (!renamingId) return;
    const trimmed = renameValue.trim();
    if (trimmed) onRename(renamingId, trimmed);
    setRenamingId(null);
  };

  const cancelRename = () => {
    setRenamingId(null);
  };

  return (
    <aside
      className="flex w-[250px] shrink-0 flex-col overflow-hidden rounded-[20px]"
      style={{
        background: "var(--hk-sidebar)",
        border: "var(--hk-column-border)",
      }}
    >
      <div
        className="border-b p-4"
        style={{ borderColor: "var(--hk-border)" }}
      >
        <div className="mb-3 flex items-center gap-2">
          <KittyGridIcon seed="sidebar-brand" className="h-9 w-9" />
          <span className="text-sm font-bold text-[var(--hk-text)]">Kitty 知识库</span>
        </div>
        <Button
          onClick={onNew}
          className="h-11 w-full rounded-full font-semibold text-white shadow"
          style={{ background: "var(--hk-primary)" }}
        >
          新建对话
        </Button>
      </div>

      <div className="p-3">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--hk-text-muted)]" />
          <Input
            placeholder="搜索对话..."
            className="border-[var(--hk-border)] bg-[var(--hk-panel-2)] pl-9 text-sm"
          />
        </div>
      </div>

      <div className="flex-1 space-y-1 overflow-y-auto px-2 pb-3">
        {conversations.map((conv) => {
          const active = conv.id === activeId;
          const isRenaming = renamingId === conv.id;

          return (
            <div
              key={conv.id}
              role="button"
              tabIndex={0}
              onClick={() => !isRenaming && onSelect(conv.id)}
              onKeyDown={(e) => {
                if (isRenaming) return;
                if (e.key === "Enter" || e.key === " ") onSelect(conv.id);
              }}
              className={cn(
                "group relative flex w-full cursor-pointer items-start gap-2 rounded-xl p-3 text-left transition-all",
                active ? "shadow-md" : "hover:bg-[var(--hk-panel-2)]"
              )}
              style={
                active
                  ? {
                      background: "var(--hk-primary)",
                      color: "#fff",
                    }
                  : undefined
              }
            >
              <KittyGridIcon seed={`conv-${conv.id}`} className="h-8 w-8 shrink-0" />
              <div className="min-w-0 flex-1 pr-12">
                {isRenaming ? (
                  <Input
                    ref={renameInputRef}
                    value={renameValue}
                    onChange={(e) => setRenameValue(e.target.value)}
                    onBlur={commitRename}
                    onClick={(e) => e.stopPropagation()}
                    onKeyDown={(e) => {
                      e.stopPropagation();
                      if (e.key === "Enter") {
                        e.preventDefault();
                        commitRename();
                      }
                      if (e.key === "Escape") {
                        e.preventDefault();
                        cancelRename();
                      }
                    }}
                    className={cn(
                      "h-7 px-2 text-sm",
                      active
                        ? "border-white/40 bg-white/15 text-white placeholder:text-white/60"
                        : "border-[var(--hk-border)] bg-[var(--hk-panel)]"
                    )}
                  />
                ) : (
                  <div
                    className="truncate text-sm font-semibold"
                    onDoubleClick={(e) => {
                      e.stopPropagation();
                      startRename(conv);
                    }}
                    title="双击重命名"
                  >
                    {conv.title}
                  </div>
                )}
                <div
                  className={cn(
                    "truncate text-xs",
                    active ? "text-white/85" : "text-[var(--hk-text-muted)]"
                  )}
                >
                  {conv.preview}
                </div>
                <div
                  className={cn(
                    "mt-1 text-[10px]",
                    active ? "text-white/70" : "text-[var(--hk-text-muted)]"
                  )}
                >
                  {conv.timestamp}
                </div>
              </div>
              {!isRenaming && (
                <div className="absolute right-2 top-3 flex gap-0.5">
                  <button
                    type="button"
                    className={cn(
                      "rounded-md p-1 opacity-0 transition-opacity group-hover:opacity-100",
                      active
                        ? "text-white/80 hover:bg-white/15 hover:text-white"
                        : "text-[var(--hk-text-muted)] hover:bg-[var(--hk-panel-2)] hover:text-[var(--hk-text)]"
                    )}
                    onClick={(e) => {
                      e.stopPropagation();
                      startRename(conv);
                    }}
                    title="重命名"
                  >
                    <Pencil className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    className={cn(
                      "rounded-md p-1 opacity-0 transition-opacity group-hover:opacity-100",
                      active
                        ? "text-white/80 hover:bg-white/15 hover:text-white"
                        : "text-[var(--hk-text-muted)] hover:bg-red-50 hover:text-red-600"
                    )}
                    onClick={(e) => {
                      e.stopPropagation();
                      onDelete(conv.id);
                    }}
                    title="删除会话"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </div>

      <div
        className="flex items-center gap-2 border-t p-3 text-xs"
        style={{ borderColor: "var(--hk-border)", color: "var(--hk-text-muted)" }}
      >
        <UserAvatar src={userAvatarUrl} className="h-8 w-8" />
        <div className="min-w-0">
          <div className="truncate font-medium text-[var(--hk-text)]">
            {userName ?? "访客"}
          </div>
          <div className="flex items-center gap-1.5">
            <span className="h-1.5 w-1.5 rounded-full bg-green-500" />
            <span>
              {roleLabel} · 在线
            </span>
          </div>
        </div>
      </div>
    </aside>
  );
}
