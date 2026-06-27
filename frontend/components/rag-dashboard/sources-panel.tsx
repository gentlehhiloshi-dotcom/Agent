"use client";

import { cn } from "@/lib/utils";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Button } from "@/components/ui/button";
import {
  FileText,
  ExternalLink,
  Copy,
  ChevronRight,
  X,
  Bookmark,
  Share2,
  Quote,
  Hash,
} from "lucide-react";
import { Source } from "./types";
import { Badge } from "@/components/ui/badge";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { Progress } from "@/components/ui/progress";

interface SourcesPanelProps {
  sources: Source[];
  selectedSourceId: string | null;
  onSelectSource: (source: Source | null) => void;
}

export function SourcesPanel({
  sources,
  selectedSourceId,
  onSelectSource,
}: SourcesPanelProps) {
  const selectedSource = sources.find((s) => s.id === selectedSourceId);

  return (
    <div className="flex flex-col h-full bg-sidebar border-l border-sidebar-border">
      {/* Header */}
      <div className="p-4 border-b border-sidebar-border">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Quote className="h-4 w-4 text-primary" />
            <h3 className="font-semibold text-sm text-foreground">文档引用</h3>
          </div>
          <Badge variant="secondary" className="text-xs">
            {sources.length} 个来源
          </Badge>
        </div>
      </div>

      <ScrollArea className="flex-1">
        {/* Selected Source Detail */}
        {selectedSource ? (
          <div className="p-4">
            {/* Close button */}
            <div className="flex items-center justify-between mb-4">
              <Badge variant="outline" className="text-primary border-primary/30">
                <Hash className="h-3 w-3 mr-1" />
                详细信息
              </Badge>
              <Button
                variant="ghost"
                size="icon"
                className="h-6 w-6"
                onClick={() => onSelectSource(null)}
              >
                <X className="h-3 w-3" />
              </Button>
            </div>

            {/* Source Card */}
            <div className="bg-source-card rounded-lg border border-border p-4 space-y-4">
              <div>
                <h4 className="font-medium text-sm text-foreground mb-1">
                  {selectedSource.title}
                </h4>
                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                  <FileText className="h-3 w-3" />
                  <span>{selectedSource.documentName}</span>
                  {selectedSource.pageNumber && (
                    <>
                      <span>•</span>
                      <span>第 {selectedSource.pageNumber} 页</span>
                    </>
                  )}
                </div>
              </div>

              {/* Relevance Score */}
              <div className="space-y-1.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-muted-foreground">相关度</span>
                  <span className="text-source-highlight font-medium">
                    {Math.round(selectedSource.relevanceScore * 100)}%
                  </span>
                </div>
                <Progress
                  value={selectedSource.relevanceScore * 100}
                  className="h-1.5 bg-secondary"
                />
              </div>

              {/* Highlighted Text */}
              <div className="space-y-2">
                <span className="text-xs text-muted-foreground">关键段落</span>
                <div className="bg-source-highlight/10 border-l-2 border-source-highlight rounded-r-md p-3">
                  <p className="text-sm text-foreground leading-relaxed">
                    {selectedSource.highlightedText}
                  </p>
                </div>
              </div>

              {/* Full Content */}
              <div className="space-y-2">
                <span className="text-xs text-muted-foreground">完整内容</span>
                <p className="text-sm text-muted-foreground leading-relaxed">
                  {selectedSource.content}
                </p>
              </div>

              {/* Actions */}
              <div className="flex items-center gap-2 pt-2 border-t border-border">
                <TooltipProvider>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button variant="outline" size="sm" className="flex-1 text-xs">
                        <ExternalLink className="h-3 w-3 mr-1" />
                        打开文档
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>在新窗口打开原文档</TooltipContent>
                  </Tooltip>
                </TooltipProvider>
                <TooltipProvider>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button variant="ghost" size="icon" className="h-8 w-8">
                        <Copy className="h-3 w-3" />
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>复制内容</TooltipContent>
                  </Tooltip>
                </TooltipProvider>
                <TooltipProvider>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button variant="ghost" size="icon" className="h-8 w-8">
                        <Bookmark className="h-3 w-3" />
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>收藏</TooltipContent>
                  </Tooltip>
                </TooltipProvider>
                <TooltipProvider>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button variant="ghost" size="icon" className="h-8 w-8">
                        <Share2 className="h-3 w-3" />
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>分享</TooltipContent>
                  </Tooltip>
                </TooltipProvider>
              </div>
            </div>
          </div>
        ) : (
          /* Source List */
          <div className="p-3 space-y-2">
            {sources.length > 0 ? (
              sources.map((source, idx) => (
                <div
                  key={source.id}
                  className={cn(
                    "group relative rounded-lg border border-border p-3 cursor-pointer transition-all duration-200",
                    "hover:bg-sidebar-accent hover:border-primary/30",
                    selectedSourceId === source.id &&
                      "bg-sidebar-accent border-primary/50"
                  )}
                  onClick={() => onSelectSource(source)}
                >
                  <div className="flex items-start gap-3">
                    <div className="flex-shrink-0 w-6 h-6 rounded bg-primary/20 flex items-center justify-center text-xs font-medium text-primary">
                      {idx + 1}
                    </div>
                    <div className="flex-1 min-w-0">
                      <h4 className="text-sm font-medium text-foreground truncate">
                        {source.title}
                      </h4>
                      <p className="text-xs text-muted-foreground mt-1 line-clamp-2">
                        {source.highlightedText}
                      </p>
                      <div className="flex items-center gap-2 mt-2">
                        <Badge
                          variant="secondary"
                          className="text-[10px] px-1.5 py-0"
                        >
                          {Math.round(source.relevanceScore * 100)}% 相关
                        </Badge>
                        <span className="text-[10px] text-muted-foreground">
                          {source.documentName}
                        </span>
                      </div>
                    </div>
                    <ChevronRight className="h-4 w-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
                  </div>
                </div>
              ))
            ) : (
              <div className="flex flex-col items-center justify-center py-12 text-center">
                <div className="w-12 h-12 rounded-full bg-secondary flex items-center justify-center mb-3">
                  <FileText className="h-5 w-5 text-muted-foreground" />
                </div>
                <p className="text-sm text-muted-foreground">暂无引用来源</p>
                <p className="text-xs text-muted-foreground/70 mt-1">
                  当AI回答问题时，相关文档引用将显示在这里
                </p>
              </div>
            )}
          </div>
        )}
      </ScrollArea>

      {/* Footer Stats */}
      {sources.length > 0 && (
        <div className="p-3 border-t border-sidebar-border">
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <span>平均相关度</span>
            <span className="text-source-highlight font-medium">
              {Math.round(
                (sources.reduce((acc, s) => acc + s.relevanceScore, 0) /
                  sources.length) *
                  100
              )}
              %
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
