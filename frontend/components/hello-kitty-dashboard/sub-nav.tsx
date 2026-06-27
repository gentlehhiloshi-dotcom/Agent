"use client";

import { KittyFace } from "./kitty-icon";
import { cn } from "@/lib/utils";

const menuItems = [
  "知识管理",
  "文档管理",
  "智能问答",
  "P端文档",
  "知识图谱",
];

interface SubNavProps {
  activeItem?: string;
  onSelect?: (item: string) => void;
}

export function SubNav({ activeItem = "智能问答", onSelect }: SubNavProps) {
  return (
    <aside
      className="w-52 shrink-0 border-r p-3"
      style={{
        background: "var(--hk-sidebar)",
        borderColor: "var(--hk-border)",
      }}
    >
      <div className="mb-4 flex items-center gap-2 rounded-2xl border border-[var(--hk-border)] bg-[var(--hk-panel)] px-3 py-2">
        <KittyFace className="h-7 w-7" bowColor="#ff5c9a" />
        <span className="text-sm font-semibold text-[var(--hk-text)]">知识导航</span>
      </div>
      <nav className="space-y-1">
        {menuItems.map((item) => {
          const active = item === activeItem;
          return (
            <button
              key={item}
              type="button"
              onClick={() => onSelect?.(item)}
              className={cn(
                "flex w-full items-center gap-2 rounded-xl px-3 py-2.5 text-left text-sm transition-all",
                active
                  ? "bg-[var(--hk-accent)]/30 font-semibold text-[var(--hk-primary)]"
                  : "text-[var(--hk-text-muted)] hover:bg-[var(--hk-panel-2)] hover:text-[var(--hk-text)]"
              )}
            >
              <KittyFace className="h-5 w-5" bowColor="#ff5c9a" />
              {item}
            </button>
          );
        })}
      </nav>
    </aside>
  );
}
