"use client";

import { useState } from "react";
import { ChevronDown, Database, Settings } from "lucide-react";
import { HeaderCenterMark, KittyGridIcon, KittyLogo } from "./kitty-icon";
import { knowledgeBases } from "./preview-data";
import { LoginDialog } from "./login-dialog";
import { SettingsDialog } from "./settings-dialog";
import { KnowledgePanel } from "./knowledge-panel";
import { ThemeId } from "@/lib/themes";
import { AiAvatarId, UserRole } from "@/lib/kitty-assets";
import { ChatMode } from "@/lib/api";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Button } from "@/components/ui/button";

interface TopHeaderProps {
  theme: ThemeId;
  onThemeChange: (theme: ThemeId) => void;
  aiAvatar: AiAvatarId;
  onAiAvatarChange: (avatar: AiAvatarId) => void;
  userAvatarUrl: string | null;
  onUserAvatarUrlChange: (url: string | null) => void;
  activeKbId: string;
  onKbChange: (kbId: string) => void;
  userRole: UserRole | null;
  userName: string | null;
  apiHealthy?: boolean | null;
  backendStatus?: { rag: boolean; agent: boolean } | null;
  chatMode: ChatMode;
  onChatModeChange: (mode: ChatMode) => void;
  onLogin: (role: UserRole, name: string) => void;
  onLogout: () => void;
}

function BackendDots({
  backendStatus,
  chatMode,
}: {
  backendStatus?: { rag: boolean; agent: boolean } | null;
  chatMode: ChatMode;
}) {
  if (!backendStatus) return null;

  const ragTitle = backendStatus.rag ? "RAG :8001 已连接" : "RAG :8001 未连接";
  const agentTitle = backendStatus.agent
    ? "Agent :8000 已连接"
    : "Agent :8000 未连接";

  return (
    <span className="flex items-center gap-1" title={`${ragTitle} · ${agentTitle}`}>
      <span
        className="h-2 w-2 rounded-full"
        title={ragTitle}
        style={{ background: backendStatus.rag ? "#4ade80" : "#f87171" }}
      />
      {chatMode === "agent" && (
        <span
          className="h-2 w-2 rounded-full"
          title={agentTitle}
          style={{ background: backendStatus.agent ? "#4ade80" : "#f87171" }}
        />
      )}
    </span>
  );
}

export function TopHeader({
  theme,
  onThemeChange,
  aiAvatar,
  onAiAvatarChange,
  userAvatarUrl,
  onUserAvatarUrlChange,
  activeKbId,
  onKbChange,
  userRole,
  userName,
  apiHealthy,
  backendStatus,
  chatMode,
  onChatModeChange,
  onLogin,
  onLogout,
}: TopHeaderProps) {
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [knowledgeOpen, setKnowledgeOpen] = useState(false);
  const [loginOpen, setLoginOpen] = useState(false);

  const activeKb = knowledgeBases.find((kb) => kb.id === activeKbId) ?? knowledgeBases[0];
  const canManageKb = userRole === "admin" || userRole === "editor";

  return (
    <>
      <header
        className="relative z-20 flex h-14 shrink-0 items-center justify-between px-4 shadow-md"
        style={{ background: "var(--hk-header)" }}
      >
        <div className="flex items-center gap-3 text-white">
          <KittyLogo className="h-9 w-9" />
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-bold tracking-wide">企业级 RAG 知识库</h1>
              {backendStatus ? (
                <BackendDots backendStatus={backendStatus} chatMode={chatMode} />
              ) : (
                apiHealthy !== null && (
                  <span
                    className="h-2 w-2 rounded-full"
                    title={apiHealthy ? "后端已连接" : "后端未连接"}
                    style={{ background: apiHealthy ? "#4ade80" : "#f87171" }}
                  />
                )
              )}
            </div>
            <p className="text-[10px] text-white/80">
              Hello Kitty · {chatMode === "agent" ? "LangGraph Agent" : "RAG 直连问答"}
            </p>
          </div>
        </div>

        <div className="pointer-events-none absolute left-1/2 top-0 -translate-x-1/2">
          <HeaderCenterMark className="h-12 w-12" />
        </div>

        <div className="flex items-center gap-2">
          <div
            className="flex h-9 overflow-hidden rounded-md border border-white/30 bg-white/10"
            title="对话模式"
          >
            <button
              type="button"
              className="px-3 text-xs font-medium transition-colors"
              style={{
                background: chatMode === "agent" ? "white" : "transparent",
                color: chatMode === "agent" ? "var(--hk-primary)" : "white",
              }}
              onClick={() => onChatModeChange("agent")}
            >
              Agent
            </button>
            <button
              type="button"
              className="px-3 text-xs font-medium transition-colors"
              style={{
                background: chatMode === "rag" ? "white" : "transparent",
                color: chatMode === "rag" ? "var(--hk-primary)" : "white",
              }}
              onClick={() => onChatModeChange("rag")}
            >
              RAG
            </button>
          </div>

          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                variant="outline"
                className="h-9 gap-2 border-white/30 bg-white/15 text-white hover:bg-white/25 hover:text-white"
              >
                <KittyGridIcon seed={activeKb.iconSeed} className="h-7 w-7" />
                <span className="max-w-[120px] truncate text-sm">{activeKb.name}</span>
                <ChevronDown className="h-4 w-4 opacity-80" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-56">
              {knowledgeBases.map((kb) => (
                <DropdownMenuItem
                  key={kb.id}
                  onClick={() => onKbChange(kb.id)}
                  className="gap-2"
                >
                  <KittyGridIcon seed={kb.iconSeed} className="h-7 w-7" />
                  {kb.name}
                </DropdownMenuItem>
              ))}
            </DropdownMenuContent>
          </DropdownMenu>

          <Button
            variant="outline"
            className="h-9 gap-2 border-white/30 bg-white/15 text-white hover:bg-white/25 hover:text-white"
            onClick={() => setKnowledgeOpen(true)}
            title="向量库总览"
          >
            <Database className="h-4 w-4" />
            <span className="hidden text-sm sm:inline">向量库</span>
          </Button>

          <Button
            variant="outline"
            size="icon"
            className="h-9 w-9 border-white/30 bg-white/15 text-white hover:bg-white/25 hover:text-white"
            onClick={() => setSettingsOpen(true)}
            title="设置"
          >
            <Settings className="h-4 w-4" />
          </Button>

          {userRole ? (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button
                  variant="outline"
                  className="h-9 gap-2 border-white/30 bg-white/15 text-white hover:bg-white/25 hover:text-white"
                >
                  <span className="flex h-7 w-7 items-center justify-center rounded-full bg-white/20 text-xs font-bold">
                    {(userName || "U").slice(0, 1).toUpperCase()}
                  </span>
                  <span className="text-sm">{userName}</span>
                  <ChevronDown className="h-4 w-4 opacity-80" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem disabled>
                  权限：
                  {userRole === "admin"
                    ? "管理员"
                    : userRole === "editor"
                      ? "编辑者"
                      : "访客"}
                </DropdownMenuItem>
                <DropdownMenuItem onClick={onLogout}>退出登录</DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          ) : (
            <Button
              className="h-9 bg-white px-4 text-[var(--hk-primary)] hover:bg-white/90"
              onClick={() => setLoginOpen(true)}
            >
              登录
            </Button>
          )}
        </div>
      </header>

      <KnowledgePanel
        open={knowledgeOpen}
        onOpenChange={setKnowledgeOpen}
        canManage={canManageKb}
      />

      <SettingsDialog
        open={settingsOpen}
        onOpenChange={setSettingsOpen}
        theme={theme}
        onThemeChange={onThemeChange}
        aiAvatar={aiAvatar}
        onAiAvatarChange={onAiAvatarChange}
        userAvatarUrl={userAvatarUrl}
        onUserAvatarUrlChange={onUserAvatarUrlChange}
      />

      <LoginDialog
        open={loginOpen}
        onOpenChange={setLoginOpen}
        onLogin={onLogin}
      />
    </>
  );
}
