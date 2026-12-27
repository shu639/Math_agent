import { FileText, Key, Library } from "lucide-vue-next";

export interface NavItem {
  label: string;
  path: string;
  icon: typeof FileText;
}
export interface NavGroup {
  label: string;
  icon: typeof FileText;
  items: NavItem[];
}

export const paperGroup: NavGroup = {
  label: "论文工作台",
  icon: FileText,
  items: [
    { label: "方案", path: "/solution", icon: FileText },
    { label: "知识库", path: "/knowledge", icon: Library },
  ],
};

export const bottomItems: NavItem[] = [
  { label: "API Keys", path: "/apikeys", icon: Key },
];
