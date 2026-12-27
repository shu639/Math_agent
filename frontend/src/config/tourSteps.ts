/**
 * 新手导览步骤配置（纯数据，由 useGuidedTour 编排）。
 *
 * - `route` 缺省 = 当前页（欢迎/收尾/侧边栏等无需切页的步骤）
 * - `selector` 缺省 = 居中 popover（无高亮元素）；否则高亮该 data-tour 锚点
 * - 文案以导航员第一人称撰写（人设见 README 智能体团队表）
 */

export interface TourStepDef {
  /** 该步所在路由；与当前路由不同时导览会自动切页并等待锚点渲染 */
  route?: string;
  /** 目标元素的 data-tour 锚点名（如 "chat-input" → [data-tour="chat-input"]） */
  selector?: string;
  title: string;
  description: string;
}

/** 导览内容版本号：改版文案后递增，可让老用户重新看到自动导览 */
export const TOUR_VERSION = "paper-v1";

export const tourSteps: TourStepDef[] = [
  {
    route: "/apikeys",
    selector: "apikeys-page",
    title: "配置模型",
    description: "生成方案前请先添加模型 API Key。浏览内置知识库无需密钥。",
  },
  {
    route: "/solution",
    selector: "solution-timeline",
    title: "方案：全流程流水线",
    description:
      "丢一道赛题进来，七位智能体接力干活：分析 → 建模 → 求解 → 验证 → 写论文。" +
      "右侧时间线实时直播每个节点的进度，图表、数据、论文最后打包带走。",
  },
  {
    route: "/knowledge",
    selector: "knowledge-tabs",
    title: "知识库：弹药库",
    description:
      "方法卡片、真题论文拆解、竞赛真题、框架模板都在这里。" +
      "方案生成时，智能体会自动来这里检索弹药；你也可以手动翻阅、导入自己的资料。",
  },
];
