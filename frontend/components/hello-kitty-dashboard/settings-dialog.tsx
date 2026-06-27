"use client";

import { useRef } from "react";
import { Upload, X } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { ThemeId, themeOptions } from "@/lib/themes";
import { AiAvatarId, aiAvatarOptions } from "@/lib/kitty-assets";
import { AiAvatar, UserAvatar } from "./kitty-icon";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";

const MAX_AVATAR_BYTES = 2 * 1024 * 1024;

interface SettingsDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  theme: ThemeId;
  onThemeChange: (theme: ThemeId) => void;
  aiAvatar: AiAvatarId;
  onAiAvatarChange: (avatar: AiAvatarId) => void;
  userAvatarUrl: string | null;
  onUserAvatarUrlChange: (url: string | null) => void;
}

export function SettingsDialog({
  open,
  onOpenChange,
  theme,
  onThemeChange,
  aiAvatar,
  onAiAvatarChange,
  userAvatarUrl,
  onUserAvatarUrlChange,
}: SettingsDialogProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;

    if (!file.type.startsWith("image/")) {
      window.alert("请上传图片文件（PNG / JPG / WEBP 等）");
      return;
    }

    if (file.size > MAX_AVATAR_BYTES) {
      window.alert("图片不能超过 2MB");
      return;
    }

    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === "string") {
        onUserAvatarUrlChange(reader.result);
      }
    };
    reader.readAsDataURL(file);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>系统设置</DialogTitle>
          <DialogDescription>
            切换主题、AI 头像，并上传你的个人头像（左下角与聊天中统一显示）。
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6 py-2">
          <section>
            <h3 className="mb-3 text-sm font-semibold">主题配色</h3>
            <div className="grid grid-cols-2 gap-2">
              {themeOptions.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onThemeChange(item.id)}
                  className={cn(
                    "rounded-xl border px-3 py-2 text-left text-sm transition-all",
                    theme === item.id
                      ? "border-[var(--hk-primary)] bg-[var(--hk-accent)]/20 font-semibold"
                      : "border-border hover:bg-muted/50"
                  )}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </section>

          <section>
            <h3 className="mb-3 text-sm font-semibold">AI 聊天头像</h3>
            <div className="flex gap-4">
              {aiAvatarOptions.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onAiAvatarChange(item.id)}
                  className={cn(
                    "flex flex-col items-center gap-2 rounded-xl border p-3 transition-all",
                    aiAvatar === item.id
                      ? "border-[var(--hk-primary)] bg-[var(--hk-accent)]/20"
                      : "border-border hover:bg-muted/50"
                  )}
                >
                  <AiAvatar avatarId={item.id} className="h-16 w-16" />
                  <span className="text-xs font-medium">{item.label}</span>
                </button>
              ))}
            </div>
          </section>

          <section>
            <h3 className="mb-3 text-sm font-semibold">我的头像</h3>
            <p className="mb-3 text-xs text-muted-foreground">
              上传后用于左下角用户信息与聊天中你的消息头像，两处保持一致。
            </p>

            <div className="flex items-center gap-4 rounded-xl border p-4">
              <UserAvatar src={userAvatarUrl} className="h-16 w-16" />
              <div className="flex flex-1 flex-col gap-2">
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/png,image/jpeg,image/webp,image/gif"
                  className="hidden"
                  onChange={handleFileChange}
                />
                <Button
                  type="button"
                  variant="outline"
                  className="gap-2"
                  onClick={() => fileInputRef.current?.click()}
                >
                  <Upload className="h-4 w-4" />
                  上传头像图片
                </Button>
                {userAvatarUrl && (
                  <Button
                    type="button"
                    variant="ghost"
                    className="gap-2 text-muted-foreground"
                    onClick={() => onUserAvatarUrlChange(null)}
                  >
                    <X className="h-4 w-4" />
                    清除头像
                  </Button>
                )}
                <p className="text-[10px] text-muted-foreground">
                  支持 PNG / JPG / WEBP，最大 2MB
                </p>
              </div>
            </div>
          </section>
        </div>
      </DialogContent>
    </Dialog>
  );
}
