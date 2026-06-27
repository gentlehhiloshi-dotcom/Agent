export type AiAvatarId = "peace" | "cool";

export interface AiAvatarOption {
  id: AiAvatarId;
  label: string;
  src: string;
}

export const aiAvatarOptions: AiAvatarOption[] = [
  {
    id: "peace",
    label: "剪刀手 Kitty",
    src: "/themes/hello-kitty-peace.png",
  },
  {
    id: "cool",
    label: "墨镜 Kitty",
    src: "/themes/hello-kitty-cool.png",
  },
];

export const defaultAiAvatar: AiAvatarId = "peace";

/** 3×3 Hello Kitty 功能图标雪碧图（图二） */
export const KITTY_GRID_SRC = "/themes/hello-kitty-icons-3x3.png";
export const KITTY_GRID_COLS = 3;
export const KITTY_GRID_ROWS = 3;
export const KITTY_GRID_COUNT = KITTY_GRID_COLS * KITTY_GRID_ROWS;

export const KITTY_LOGO_SRC = "/themes/hello-kitty-avatar.png";

export type UserRole = "admin" | "editor" | "viewer";

export interface UserRoleOption {
  id: UserRole;
  label: string;
  description: string;
}

export const userRoleOptions: UserRoleOption[] = [
  { id: "admin", label: "管理员", description: "全部功能 + 系统设置" },
  { id: "editor", label: "编辑者", description: "上传文档 + 智能问答" },
  { id: "viewer", label: "访客", description: "仅可浏览与问答" },
];

export function hashSeed(seed: string): number {
  let hash = 0;
  for (let i = 0; i < seed.length; i += 1) {
    hash = (hash << 5) - hash + seed.charCodeAt(i);
    hash |= 0;
  }
  return Math.abs(hash);
}

export function gridIndexFromSeed(seed: string): number {
  return hashSeed(seed) % KITTY_GRID_COUNT;
}

export function gridPosition(index: number): { x: string; y: string } {
  const col = index % KITTY_GRID_COLS;
  const row = Math.floor(index / KITTY_GRID_COLS);
  const maxCol = KITTY_GRID_COLS - 1;
  const maxRow = KITTY_GRID_ROWS - 1;
  return {
    x: `${maxCol === 0 ? 0 : (col / maxCol) * 100}%`,
    y: `${maxRow === 0 ? 0 : (row / maxRow) * 100}%`,
  };
}
