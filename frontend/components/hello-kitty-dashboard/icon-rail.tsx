"use client";

import {
  BookOpen,
  FileUp,
  MessageCircle,
  Settings,
  Sparkles,
} from "lucide-react";
import { KittyFace } from "./kitty-icon";
import { cn } from "@/lib/utils";

const railItems = [
  { icon: KittyFace, label: "首页" },
  { icon: FileUp, label: "上传" },
  { icon: BookOpen, label: "文档" },
  { icon: MessageCircle, label: "问答" },
  { icon: Settings, label: "设置" },
];

interface IconRailProps {
  activeIndex?: number;
}

export function IconRail({ activeIndex = 3 }: IconRailProps) {
  return (
    <aside
      className="flex w-[72px] flex-col items-center gap-3 border-r py-4"
      style={{
        background: "var(--hk-rail)",
        borderColor: "var(--hk-border)",
      }}
    >
      {railItems.map((item, index) => {
        const Icon = item.icon;
        const active = index === activeIndex;
        return (
          <button
            key={item.label}
            type="button"
            title={item.label}
            className={cn(
              "flex h-12 w-12 items-center justify-center rounded-2xl border transition-all",
              active
                ? "scale-105 border-[var(--hk-primary)] bg-[var(--hk-primary)] text-white shadow-lg"
                : "border-[var(--hk-border)] bg-[var(--hk-panel)] text-[var(--hk-primary)] hover:scale-105"
            )}
          >
            {item.icon === KittyFace ? (
              <KittyFace className="h-7 w-7" bowColor={active ? "#ff5c9a" : "#ff5c9a"} />
            ) : (
              <Icon className="h-5 w-5" />
            )}
          </button>
        );
      })}
      <div className="mt-auto">
        <Sparkles className="h-5 w-5 text-[var(--hk-primary)]" />
      </div>
    </aside>
  );
}
