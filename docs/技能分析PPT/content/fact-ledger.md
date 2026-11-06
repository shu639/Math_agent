# 事实与来源清单（2026-11-06）

## 一、Claude Code Skill 机制（通用原理）

- Skill = 目录 + `SKILL.md`；frontmatter 告诉 Claude「何时用」，正文告诉「怎么用」。
- 三级渐进披露：元数据（约 100 tokens/技能）→ 正文（建议 <500 行）→ 资源（按需读取；脚本执行不读入上下文）。
- Agent Skills 规范（API/claude.ai）：`name` ≤64、`description` ≤1024；Claude Code 中字段可缺省（name 取目录名，description 取正文首行），列表按 1,536 字符截断。
- 自定义斜杠命令已并入 Skill；内置命令（/help、/compact）仍执行固定逻辑。
- 与相邻概念的边界：CLAUDE.md（每次会话全量加载）、Subagent（独立上下文）、MCP（外部工具协议）、Hook（生命周期事件）。
- 来源：`code.claude.com/docs/en/skills`、`code.claude.com/docs/en/features-overview`、`platform.claude.com/docs/.../agent-skills/overview`（2026-11 访问）。

## 二、本项目技能系统（同构实践）

- 参考来源：DSH `dsh-skill`；与 Claude Code 同构设计，不是同一实现。见 `Math_agent/docs/agent-skills.md` 第 17–24 行。
- 目录：`Math_agent/backend/app/skills/<name>/SKILL.md`，共 7 个：
  - `optimization-modeling`：optimization / graph_theory → modeling，priority 10
  - `prediction-modeling`：prediction / statistics → modeling，priority 10
  - `evaluation-modeling`：evaluation → modeling，priority 10
  - `sensitivity-analysis`：不限题型 → verification，priority 20
  - `paper-structure`：不限题型 → writing，priority 20
  - `chart-standards`：不限题型 → solving / data_preprocessing，priority 30
  - `chart-templates`：不限题型 → solving / data_preprocessing，priority 25
- `loader.py`：`matches()` 依次判断 `auto` → `problem_types` → `agents`；`description` 不参与匹配；排序 `(-priority, name)`；`MAX_SKILL_BODY_CHARS = 6000`（只对**单份** `SKILL.md` 正文生效）；坏技能跳过并告警。
- `resolve_skills("optimization", None)` 实测命中 5 个：chart-standards、chart-templates、paper-structure、sensitivity-analysis、optimization-modeling。
- 单份正文长度实测：chart-standards 1902、chart-templates 3593、optimization-modeling 920、paper-structure 878、prediction-modeling 750、evaluation-modeling 735、sensitivity-analysis 711；全部低于 6000，未触发截断。
- `render_skills_section()` 拼接长度实测：analysis 0、modeling 1041、data_preprocessing 5766、solving 5766、verification 833、writing 986。**拼接小节没有总长度上限**，不能与单份 6000 相减。
- 真实事件：`backend/data/task_events/e2e_test.jsonl` 的 `plan` 事件（2026-10-23，seq 6）含上述 5 个 skills。旧任务没有该字段。
- 前端：`frontend/src/components/ProgressTimeline.vue` 第 54–71 行「§ 装配技能（按题型自动加载）」；空数组不渲染。

## 三、团队分工

- 来源：`答辩准备/q3_data.py` C18–C19。
- 原文：「三个人，两位写代码、一位做材料。代码按模块分——一位主后端的多智能体流水线、混合检索与代码沙箱，一位主前端与学习中心的数据链路；接口用接口文档对齐，知识库内容两边各写一半、互相校对。第三位负责作品说明书、演示视频和答辩材料。」
- 协作（C20）：「走主干加分支，提交前过持续集成——后端跑代码风格检查和单元测试，前端跑类型检查和格式检查，两边都过才合。接口用接口文档和类型定义对齐。」
- 团队 3 人：张信哲、靳舒、朱轶笑（按材料署名顺序）；指导教师赵彦勇。材料未给出姓名—角色对应关系，PPT 卡片只写职责，姓名统一放页眉。

## 四、口径红线

- 不写知识库数量（存在 47/16/24/3、89/17/38/3、86/32/38/3、81/32/41/3 多套口径）。
- 不用 `作品说明/content.py` v1.1 的 2 人封面口径。
- 不引用已不存在的任务 ID（`864ab2e3`、`9ad383ce`）。
- 不写仓库地址（README 与本地 remote 不一致）；不声称开源可分发（仓库无 LICENSE）。
- 统一说“同构设计”，不写“复刻/同款/完全一致”。

## 五、截图

- `assets/solution-timeline-2026-08.png`：由 `1123/8月26日(1).png` 裁切（1728×1080 → 1728×972），遮挡右上角账号名与 Task ID。
- 仅用于第 13 页“界面使任务状态可见，成为协作的共享上下文”的结构证据；不用于证明“§ 装配技能”（该标签 2026-10 才上线）。
