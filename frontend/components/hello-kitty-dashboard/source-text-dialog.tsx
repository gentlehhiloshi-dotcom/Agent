"use client";

import { Source } from "@/components/rag-dashboard/types";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Badge } from "@/components/ui/badge";

interface SourceTextDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  sources: Source[];
  activeSource: Source | null;
}

export function SourceTextDialog({
  open,
  onOpenChange,
  sources,
  activeSource,
}: SourceTextDialogProps) {
  const list = activeSource ? [activeSource] : sources;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="flex max-h-[85vh] flex-col overflow-hidden sm:max-w-2xl">
        <DialogHeader className="shrink-0">
          <DialogTitle>
            {activeSource ? "引用原文" : "全部相关文档"}
          </DialogTitle>
          <DialogDescription>
            {activeSource
              ? `${activeSource.documentName} · 相关度 ${Math.round(activeSource.relevanceScore * 100)}%`
              : `共 ${sources.length} 条引用片段`}
          </DialogDescription>
        </DialogHeader>

        <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain pr-1">
          <div className="space-y-4 pb-1">
            {list.map((source) => (
              <article
                key={source.id}
                className="rounded-xl border p-4"
                style={{ borderColor: "var(--hk-border)" }}
              >
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  <span className="text-sm font-semibold">{source.title}</span>
                  <Badge variant="outline">
                    {Math.round(source.relevanceScore * 100)}%
                  </Badge>
                </div>
                <p className="mb-2 text-xs text-muted-foreground">
                  {source.documentName}
                </p>
                <pre className="whitespace-pre-wrap break-words font-sans text-sm leading-relaxed text-[var(--hk-text)]">
                  {source.content}
                </pre>
              </article>
            ))}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
