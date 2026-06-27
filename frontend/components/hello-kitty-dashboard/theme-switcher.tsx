"use client";

import { ThemeId, themeOptions } from "@/lib/themes";
import { cn } from "@/lib/utils";

interface ThemeSwitcherProps {
  value: ThemeId;
  onChange: (theme: ThemeId) => void;
}

export function ThemeSwitcher({ value, onChange }: ThemeSwitcherProps) {
  return (
    <div className="flex flex-wrap gap-2">
      {themeOptions.map((theme) => (
        <button
          key={theme.id}
          type="button"
          onClick={() => onChange(theme.id)}
          className={cn(
            "rounded-full border px-3 py-1.5 text-xs font-medium transition-all",
            value === theme.id
              ? "border-[var(--hk-primary)] bg-[var(--hk-primary)] text-white shadow-md"
              : "border-[var(--hk-border)] bg-[var(--hk-panel)] text-[var(--hk-text)] hover:scale-[1.02]"
          )}
        >
          {theme.label}
        </button>
      ))}
    </div>
  );
}
