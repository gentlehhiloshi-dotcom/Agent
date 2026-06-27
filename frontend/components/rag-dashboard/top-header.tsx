"use client";

import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
} from "@/components/ui/dropdown-menu";
import {
  Database,
  ChevronDown,
  FileText,
  Settings,
  User,
  LogOut,
  Bell,
  HelpCircle,
} from "lucide-react";
import { KnowledgeBase } from "./types";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";

interface TopHeaderProps {
  knowledgeBases: KnowledgeBase[];
  activeKnowledgeBase: KnowledgeBase | null;
  onSelectKnowledgeBase: (kb: KnowledgeBase) => void;
  apiHealthy?: boolean | null;
}

export function TopHeader({
  knowledgeBases,
  activeKnowledgeBase,
  onSelectKnowledgeBase,
  apiHealthy = null,
}: TopHeaderProps) {
  return (
    <header className="h-14 border-b border-border bg-card flex items-center justify-between px-4">
      {/* Left: Logo & Knowledge Base Selector */}
      <div className="flex items-center gap-4">
        {/* Logo */}
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
            <Database className="h-4 w-4 text-primary-foreground" />
          </div>
          <span className="font-semibold text-lg text-foreground">RAG</span>
          <Badge variant="secondary" className="text-[10px] px-1.5 py-0">
            Enterprise
          </Badge>
          {apiHealthy !== null && (
            <Badge
              variant={apiHealthy ? "secondary" : "destructive"}
              className="text-[10px] px-1.5 py-0"
            >
              {apiHealthy ? "API 在线" : "API 离线"}
            </Badge>
          )}
        </div>

        {/* Separator */}
        <div className="h-6 w-px bg-border" />

        {/* Knowledge Base Selector */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button
              variant="ghost"
              className="gap-2 text-sm font-medium hover:bg-secondary"
            >
              <span className="text-base">{activeKnowledgeBase?.icon || "📚"}</span>
              <span className="max-w-[180px] truncate">
                {activeKnowledgeBase?.name || "选择知识库"}
              </span>
              <ChevronDown className="h-4 w-4 text-muted-foreground" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start" className="w-72">
            <div className="px-2 py-1.5 text-xs font-medium text-muted-foreground">
              切换知识库
            </div>
            {knowledgeBases.map((kb) => (
              <DropdownMenuItem
                key={kb.id}
                onClick={() => onSelectKnowledgeBase(kb)}
                className={cn(
                  "flex items-start gap-3 p-3 cursor-pointer",
                  activeKnowledgeBase?.id === kb.id && "bg-accent"
                )}
              >
                <span className="text-xl">{kb.icon}</span>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between">
                    <span className="font-medium text-sm">{kb.name}</span>
                    {activeKnowledgeBase?.id === kb.id && (
                      <div className="w-2 h-2 rounded-full bg-primary" />
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground mt-0.5 truncate">
                    {kb.description}
                  </p>
                  <div className="flex items-center gap-2 mt-1">
                    <FileText className="h-3 w-3 text-muted-foreground" />
                    <span className="text-[10px] text-muted-foreground">
                      {kb.documentCount} 个文档
                    </span>
                  </div>
                </div>
              </DropdownMenuItem>
            ))}
            <DropdownMenuSeparator />
            <DropdownMenuItem className="gap-2 text-primary">
              <Settings className="h-4 w-4" />
              管理知识库
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>

      {/* Right: Actions & User */}
      <div className="flex items-center gap-2">
        <Button variant="ghost" size="icon" className="text-muted-foreground hover:text-foreground">
          <HelpCircle className="h-4 w-4" />
        </Button>
        <Button variant="ghost" size="icon" className="text-muted-foreground hover:text-foreground relative">
          <Bell className="h-4 w-4" />
          <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-primary rounded-full" />
        </Button>
        
        <div className="h-6 w-px bg-border mx-1" />

        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="gap-2 px-2">
              <Avatar className="h-7 w-7">
                <AvatarFallback className="bg-primary/20 text-primary text-xs">
                  管理
                </AvatarFallback>
              </Avatar>
              <span className="text-sm font-medium hidden md:inline">管理员</span>
              <ChevronDown className="h-3 w-3 text-muted-foreground" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-48">
            <DropdownMenuItem>
              <User className="h-4 w-4 mr-2" />
              个人设置
            </DropdownMenuItem>
            <DropdownMenuItem>
              <Settings className="h-4 w-4 mr-2" />
              系统设置
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem className="text-destructive">
              <LogOut className="h-4 w-4 mr-2" />
              退出登录
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  );
}
