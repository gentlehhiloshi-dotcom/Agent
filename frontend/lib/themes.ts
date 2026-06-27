export type ThemeId = "pink-white" | "blue-white-red" | "pink-black" | "deep-purple";

export interface ThemeOption {
  id: ThemeId;
  label: string;
  description: string;
}

export const themeOptions: ThemeOption[] = [
  {
    id: "pink-white",
    label: "紫粉配色",
    description: "紫粉柔和底 + 洋红强调",
  },
  {
    id: "blue-white-red",
    label: "蓝白红配色",
    description: "红色为主、蓝色点缀，参考图四风格",
  },
  {
    id: "pink-black",
    label: "紫粉黑配色",
    description: "暗底 + 洋红紫粉强调，参考图一风格",
  },
  {
    id: "deep-purple",
    label: "紫红配色",
    description: "偏红的深紫红氛围",
  },
];

export const defaultTheme: ThemeId = "pink-white";
