"use client";

import { Source } from "@/components/rag-dashboard/types";
import { KittyGridIcon } from "./kitty-icon";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

interface SourcesPanelProps {
  sources: Source[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  onViewSource: (source: Source) => void;
  onViewAllSources: () => void;
}

export function SourcesPanel({
  sources,
  selectedId,
  onSelect,
  onViewSource,
  onViewAllSources,
}: SourcesPanelProps) {
  return (
    <aside
      className="flex w-[300px] shrink-0 flex-col overflow-hidden rounded-[20px]"
      style={{
        background: "var(--hk-sidebar)",
        border: "var(--hk-column-border)",
      }}
    >
      <div
        className="flex items-center justify-between border-b px-4 py-3"
        style={{ borderColor: "var(--hk-border)" }}
      >
        <div className="flex items-center gap-2">
          <KittyGridIcon seed="sources-title" className="h-8 w-8" />
          <h2 className="text-sm font-bold text-[var(--hk-text)]">文档引用</h2>
        </div>
        <Badge
          className="rounded-full px-2 text-[10px] text-white"
          style={{ background: "var(--hk-primary)" }}
        >
          {sources.length}
        </Badge>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto p-3">
        {sources.length === 0 ? (
          <div
            className="rounded-2xl border border-dashed p-6 text-center text-xs text-[var(--hk-text-muted)]"
            style={{ borderColor: "var(--hk-border)" }}
          >
            发送问题后，相关文档引用会显示在这里
          </div>
        ) : (
          sources.map((source, index) => {
            const active = selectedId === source.id;
            return (
              <div
                key={source.id}
                role="button"
                tabIndex={0}
                onClick={() => onSelect(source.id)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    onSelect(source.id);
                  }
                }}
                className={cn(
                  "w-full cursor-pointer rounded-2xl border p-3 text-left transition-all",
                  active ? "shadow-md" : "hover:shadow-sm"
                )}
                style={{
                  borderColor: active ? "var(--hk-primary)" : "var(--hk-border)",
                  background: active ? "var(--hk-panel-2)" : "var(--hk-panel)",
                }}
              >
                <div className="mb-2 flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <KittyGridIcon seed={`source-${index}`} className="h-7 w-7" />
                    <span className="text-sm font-semibold text-[var(--hk-text)]">
                      {source.title}
                    </span>
                  </div>
                  <span
                    className="text-xs font-bold"
                    style={{ color: "var(--hk-primary)" }}
                  >
                    {Math.round(source.relevanceScore * 100)}%
                  </span>
                </div>
                <p className="line-clamp-2 text-xs text-[var(--hk-text-muted)]">
                  {source.highlightedText}
                </p>
                <p className="mt-2 text-[10px] text-[var(--hk-text-muted)]">
                  {source.documentName}
                </p>
                {active && (
                  <Button
                    variant="outline"
                    size="sm"
                    className="mt-2 h-8 w-full gap-1 text-xs"
                    style={{
                      borderColor: "var(--hk-primary)",
                      color: "var(--hk-primary)",
                    }}
                    onClick={(e) => {
                      e.stopPropagation();
                      onViewSource(source);
                    }}
                  >
                    <KittyGridIcon seed="action-view-source" className="h-5 w-5" />
                    查看原文
                  </Button>
                )}
              </div>
            );
          })
        )}
      </div>

      <div className="border-t p-3" style={{ borderColor: "var(--hk-border)" }}>
        <Button
          variant="outline"
          className="h-9 w-full gap-1 text-xs"
          style={{ borderColor: "var(--hk-primary)", color: "var(--hk-primary)" }}
          disabled={sources.length === 0}
          onClick={onViewAllSources}
        >
          <KittyGridIcon seed="action-view-all" className="h-5 w-5" />
          查看所有相关文档
        </Button>
      </div>
    </aside>
  );
}
