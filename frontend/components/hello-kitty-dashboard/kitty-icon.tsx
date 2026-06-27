import { User } from "lucide-react";
import { cn } from "@/lib/utils";
import {
  AiAvatarId,
  aiAvatarOptions,
  gridIndexFromSeed,
  gridPosition,
  KITTY_GRID_COLS,
  KITTY_GRID_ROWS,
  KITTY_GRID_SRC,
  KITTY_LOGO_SRC,
} from "@/lib/kitty-assets";

export function KittyLogo({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <img
      src={KITTY_LOGO_SRC}
      alt=""
      aria-hidden="true"
      draggable={false}
      className={cn("shrink-0 rounded-full object-contain", className)}
    />
  );
}

export function KittyGridIcon({
  seed,
  gridIndex,
  className = "h-8 w-8",
}: {
  seed?: string;
  gridIndex?: number;
  className?: string;
}) {
  const index = gridIndex ?? (seed ? gridIndexFromSeed(seed) : 0);
  const pos = gridPosition(index);

  return (
    <span
      className={cn(
        "inline-block shrink-0 overflow-hidden rounded-full bg-white shadow-sm",
        "ring-[3px] ring-white",
        className
      )}
      style={{
        backgroundImage: `url(${KITTY_GRID_SRC})`,
        backgroundSize: `${KITTY_GRID_COLS * 100}% ${KITTY_GRID_ROWS * 100}%`,
        backgroundPosition: `${pos.x} ${pos.y}`,
        backgroundRepeat: "no-repeat",
      }}
      aria-hidden="true"
    />
  );
}

export function AiAvatar({
  avatarId,
  className = "h-12 w-12",
}: {
  avatarId: AiAvatarId;
  className?: string;
}) {
  const option =
    aiAvatarOptions.find((item) => item.id === avatarId) ?? aiAvatarOptions[0];

  return (
    <img
      src={option.src}
      alt={option.label}
      draggable={false}
      className={cn(
        "shrink-0 rounded-2xl bg-white object-contain p-0.5 ring-2 ring-white/90 shadow-md",
        className
      )}
    />
  );
}

/** 用户自定义头像：左下角 + 聊天中「我」共用 */
export function UserAvatar({
  src,
  className = "h-10 w-10",
}: {
  src: string | null;
  className?: string;
}) {
  if (src) {
    return (
      <img
        src={src}
        alt="我的头像"
        draggable={false}
        className={cn(
          "shrink-0 rounded-full object-cover ring-2 ring-white shadow-sm",
          className
        )}
      />
    );
  }

  return (
    <div
      className={cn(
        "flex shrink-0 items-center justify-center rounded-full text-white shadow-sm ring-2 ring-white",
        className
      )}
      style={{ background: "var(--hk-primary)" }}
    >
      <User className="h-[45%] w-[45%]" />
    </div>
  );
}

export function HeaderCenterMark({ className = "h-12 w-12" }: { className?: string }) {
  return (
    <img
      src="/themes/hello-kitty-peace.png"
      alt=""
      aria-hidden="true"
      draggable={false}
      className={cn(
        "shrink-0 rounded-b-2xl bg-white object-contain p-1 shadow-lg ring-2 ring-white",
        className
      )}
    />
  );
}
