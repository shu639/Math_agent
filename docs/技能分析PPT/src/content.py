# -*- coding: utf-8 -*-
"""All copy, data and speaker notes for the 15-slide course report.

Facts were verified against Math_agent/backend/app/skills/loader.py and
backend/data/task_events/e2e_test.jsonl on 2026-11-06.  See content/fact-ledger.md.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# 1. Cover
# ---------------------------------------------------------------------------
COVER = {
    "kicker": "课程汇报 · 技能分析",
    "title": "技能如何被组织",
    "subtitle": "Claude Code Skill 机制、一个同构实践与三人分工",
    "abstract": (
        "本报告不讨论模型参数，而讨论“能力如何被组织”：机器侧看 7 个技能"
        "如何按题型与角色被选中，人侧看 3 名成员如何通过接口与校对接上。"
        "两条线共享同一套组织原则：单元、发现、匹配、装配、隔离。"
    ),
    "columns": [
        ("机器侧", "7 个 SKILL.md", "按题型 × 角色被选中"),
        ("人的侧", "3 条能力线", "接口文档 · CI · 交叉校对"),
        ("共同问题", "能力如何被复用", "把隐性能力变成显性接口"),
    ],
    "meta_1": "数学建模多智能体学习与辅助平台 · 一只特立独行的组",
    "meta_2": "张信哲、靳舒、朱轶笑 · 指导教师 赵彦勇 · 2026 年 11 月",
    "footnote": "本报告数字以 2026-11 工作区实测为准；界面截图为 2026-08 历史截图。",
}

# ---------------------------------------------------------------------------
# 2. Why skill as the unit of analysis
# ---------------------------------------------------------------------------
PROBLEMS = [
    ("01", "提示词写死", "所有题型共用一套指令，越写越长，仍然不可检索。"),
    ("02", "知识只给内容，不给流程", "知道 TOPSIS 是什么，不等于知道这类题该按什么顺序做。"),
    ("03", "能力不可发现", "加一项能力，只能改代码或继续加长 prompt。"),
]
CLAIM = {
    "title": "把“会做”拆成能力单元",
    "body": "有名字 · 有触发条件 · 有正文 · 有装配位置",
    "note": "不是更长的提示词，而是可发现、可匹配、可复用的部件。",
}
TWO_LINES = [
    ("机器侧", "7 个 SKILL.md", "按题型 × 角色装配"),
    ("人的侧", "3 条能力线", "按接口与校对协作"),
]
TWO_LINES_NOTE = "分析单位的选择，决定了后面能看到什么。"

# ---------------------------------------------------------------------------
# 3. Skill anatomy and progressive disclosure
# ---------------------------------------------------------------------------
SKILL_TREE = """my-skill/
├─ SKILL.md        # 必需：指令；frontmatter 推荐
├─ reference.md    # 可选：细节参考
├─ examples.md     # 可选：示例
└─ scripts/
   └─ helper.py    # 可选：执行，不读入上下文"""

SKILL_MD = """---
name: pdf-processing
description: Extract text and tables from PDF files.
  Use when the user mentions PDFs or forms.
---

# PDF Processing

## Quick start
Use pdfplumber to extract text; see FORMS.md for forms."""

SKILL_LEVELS = [
    ("01", "元数据层", "启动时加载 name + description", "约 100 tokens / 技能"),
    ("02", "正文层", "被触发时加载 SKILL.md 正文", "建议 < 500 行"),
    ("03", "资源层", "按需读取 references / scripts", "脚本执行，不读入上下文"),
]
SKILL_CALLOUT = "description 决定“什么时候用”，正文决定“怎么用”。"
SKILL_FOOTNOTE = (
    "Agent Skills 规范（API/claude.ai）：name ≤64、description ≤1024；Claude Code 中字段可缺省"
    "（name 取目录名，description 取正文首行），列表按 1,536 字符截断。来源："
    "code.claude.com/docs/en/skills；platform.claude.com/docs/.../agent-skills/overview（2026-11 访问）。"
)

# ---------------------------------------------------------------------------
# 4. Skill vs adjacent concepts
# ---------------------------------------------------------------------------
ADJACENT_HEAD = ["概念", "本质", "何时进入上下文", "触发方式", "典型用途"]
ADJACENT = [
    ["CLAUDE.md", "持久规则与事实", "启动时加载项目/用户级；嵌套按访问加载", "自动、始终",
     "构建命令、代码规范"],
    ["Skill", "可复用知识与流程", "启动只加载 name/description；触发后加载正文",
     "`/name` 或按 description 自动匹配", "部署清单、评审流程、领域规范"],
    ["Subagent", "独立上下文的工作者", "独立上下文，只回传摘要", "Claude 委派 / `@agent`",
     "大量文件阅读、并行任务"],
    ["MCP server", "连接外部系统的协议", "工具名启动加载，schema 按需", "工具调用",
     "数据库、浏览器、Slack"],
    ["Hook", "生命周期事件脚本", "零上下文（除非回传输出）", "事件触发",
     "每次编辑后 lint、拦截危险命令"],
]
ADJACENT_HINT = "Skill 管“知识怎么按需到达”；Hook 管“事情必须发生”；Subagent 管“上下文别被淹没”。"
ADJACENT_FOOTNOTE = (
    "自定义斜杠命令已并入 Skill；内置命令（/help、/compact）仍执行固定逻辑。"
    "来源：code.claude.com/docs/en/features-overview、/skills（2026-11 访问）。"
)

# ---------------------------------------------------------------------------
# 5. Isomorphic implementation
# ---------------------------------------------------------------------------
ISO_HEAD = ["维度", "通用 Skill 形态", "本项目实现", "为什么这样改"]
ISO_ROWS = [
    ["存放位置", "`.claude/skills/<name>/SKILL.md`", "`backend/app/skills/<name>/SKILL.md`",
     "技能随代码评审与测试"],
    ["元数据", "name、description", "增加 problem_types、agents、auto、priority",
     "让“何时用”可被程序判断"],
    ["触发方式", "description 语义匹配 / `/name`", "题型 × 角色规则匹配 + priority 排序",
     "流水线需要确定性与可复现"],
    ["正文加载", "按需加载", "按需加载 + 单份 6000 字符上限", "防止技能挤占上下文"],
    ["失败处理", "加载失败不影响其他技能", "解析失败跳过并告警，不中断流水线",
     "一个坏技能不能拖垮整条任务"],
]
ISO_QUOTE = "技能是指令，不是资料；同构，不是同一实现。"
ISO_FOOTNOTE = (
    "本项目技能系统的参考来源是 DSH `dsh-skill`，与 Claude Code 属同构设计，"
    "不是同一实现。来源：Math_agent/docs/agent-skills.md；backend/app/skills/loader.py（2026-11 实测）。"
)

# ---------------------------------------------------------------------------
# 6. Skill catalog
# ---------------------------------------------------------------------------
SKILLS_HEAD = ["组", "技能", "题型", "装配角色", "priority"]
SKILLS = [
    ["建模规范", "optimization-modeling", "optimization / graph_theory", "modeling", "10"],
    ["建模规范", "prediction-modeling", "prediction / statistics", "modeling", "10"],
    ["建模规范", "evaluation-modeling", "evaluation", "modeling", "10"],
    ["验证", "sensitivity-analysis", "不限题型", "verification", "20"],
    ["写作", "paper-structure", "不限题型", "writing", "20"],
    ["图表", "chart-standards", "不限题型", "solving / data_preprocessing", "30"],
    ["图表", "chart-templates", "不限题型", "solving / data_preprocessing", "25"],
]
SKILLS_HINT = (
    "3 个建模技能的 agents 字段都指向 modeling，按题型只命中其一；2 个图表技能给"
    "solving 与 data_preprocessing——技能与 agent 不是一一对应。"
)
SKILLS_FOOTNOTE = (
    "来源：backend/app/skills/*/SKILL.md（2026-11 实测，共 7 个）；"
    "文档旧稿的数量少于当前实现。"
)

# ---------------------------------------------------------------------------
# 7. Resolve logic
# ---------------------------------------------------------------------------
RESOLVE_STEPS = [
    ("problem_type", "分类器输出，例如 optimization"),
    ("catalog_for_problem()", "按题型解析一次，得到技能名列表，写入 state 与 plan 事件"),
    ("section_for_agent()", "按角色过滤；active 非空时取交集，为空（旧任务恢复）则按题型重解析"),
    ("render_skills_section()", "拼成 `## 专业技能` 小节，追加到 system prompt"),
]
MATCHES_CODE = """def matches(self, problem_type, agent_role=None):
    if not self.auto:
        return False
    if self.problem_types and problem_type not in self.problem_types:
        return False
    if (agent_role is not None and self.agents
            and agent_role not in self.agents):
        return False
    return True"""
RESOLVE_CALLOUT = (
    "`agent_role=None` 表示不过滤角色，不是“必须匹配空角色”。"
    "这是 2026-10-13 端到端跑通时发现并修掉的 bug。"
)
RESOLVE_HINT = "`description` 只用于展示与提示词小节，不参与 `matches`；排序键是 `(-priority, name)`。"
RESOLVE_FOOTNOTE = (
    "来源：backend/app/skills/loader.py 第 65–78、188 行；"
    "backend/app/core/skill_context.py。"
)

# ---------------------------------------------------------------------------
# 8. Real plan event
# ---------------------------------------------------------------------------
PLAN_JSON = """{
  "event": "plan",
  "node": "plan_execution",
  "task_id": "e2e_test",
  "seq": 6,
  "data": {
    "skills": [
      "chart-standards",
      "chart-templates",
      "paper-structure",
      "sensitivity-analysis",
      "optimization-modeling"
    ]
  }
}"""
PLAN_CARDS = [
    ("chart-standards", "不限题型 → solving / data_preprocessing", "30"),
    ("chart-templates", "不限题型 → solving / data_preprocessing", "25"),
    ("paper-structure", "不限题型 → writing", "20"),
    ("sensitivity-analysis", "不限题型 → verification", "20"),
    ("optimization-modeling", "optimization → modeling", "10"),
]
PLAN_MISSED = "未命中：prediction-modeling（prediction / statistics）、evaluation-modeling（evaluation）——题型不匹配。"
PLAN_ORDER = "排序：priority 30 > 25 > 20 = 20 > 10；同优先级按 name 升序。"
PLAN_FOOTNOTE = (
    "JSON 为节选，省略 timestamp、plan、reasons。来源：backend/data/task_events/e2e_test.jsonl，"
    "2026-10-23，seq 6；端到端测试任务。旧任务的 plan 事件没有 skills 字段。"
)

# ---------------------------------------------------------------------------
# 9. Prompt assembly
# ---------------------------------------------------------------------------
ASSEMBLY_STACK = [
    ("SKILL.md", "load_skill() 读正文"),
    ("render_skills_section()", "加 `## 专业技能` 小节"),
    ("agent system prompt", "原有指令 + 技能小节"),
    ("模型调用", "只改提示词，不改图拓扑"),
]
SKILL_BODIES = [
    ("chart-standards", 1902),
    ("chart-templates", 3593),
    ("optimization-modeling", 920),
    ("paper-structure", 878),
    ("prediction-modeling", 750),
    ("evaluation-modeling", 735),
    ("sensitivity-analysis", 711),
]
ROLE_LOADS = [
    ("analysis", 0),
    ("modeling", 1041),
    ("data_preprocessing", 5766),
    ("solving", 5766),
    ("verification", 833),
    ("writing", 986),
]
ASSEMBLY_CONSTRAINTS = [
    "单份正文上限 6000：当前 7 份为 711–3593，未触发；超限会截断并告警，提示拆成 references/。",
    "按角色拼接：solving / data_preprocessing 各 5766；拼接小节不设总上限。技能只追加内容，不改图拓扑。",
]
ASSEMBLY_FOOTNOTE = (
    "正文长度来自 `load_skill().body`；角色拼接长度来自 `render_skills_section()`，"
    "含小节标题与描述；均为 2026-11 实测。"
)

# ---------------------------------------------------------------------------
# 10. Failure modes
# ---------------------------------------------------------------------------
FAIL_HEAD = ["失效模式", "现象", "对策", "仍存风险"]
FAIL_ROWS = [
    ["frontmatter 解析边界", "曾出现（已修复）：旧版按 `---` 全量切分；正文没有 `---` 时只得到两段、误判未闭合，技能全被跳过，任务仍 completed",
     "定位首个闭合标记 + 单测", "解析失败只告警，仍靠日志发现"],
    ["角色过滤", "曾出现（已修复）：把“无角色”误读为“必须匹配空角色”，技能目录为空但任务仍 completed",
     "`agent_role=None` 不过滤 + 回归测试", "旧任务恢复依赖重新解析"],
    ["文档漂移", "当前仍存在：文档写 5 个技能、说 description 是匹配依据；代码实际 7 个、按字段匹配",
     "以目录与实测为准，生成事实清单", "文档更新滞后"],
]
FAIL_QUOTE = "功能悄悄失效、任务照样成功，比直接报错更危险。"
FAIL_HINT = "`SKILLS_ENABLED` 只出现在文档里，代码中没有这个开关——这也是文档漂移的一种。"
FAIL_FOOTNOTE = "来源：Math_agent/docs/agent-skills.md；backend/app/skills/loader.py；2026-11 实测。"

# ---------------------------------------------------------------------------
# 11. Transition
# ---------------------------------------------------------------------------
TRANSITION_LEFT = [
    ("单元", "SKILL.md"),
    ("发现", "frontmatter"),
    ("匹配", "题型 × 角色"),
    ("装配", "system prompt"),
    ("隔离", "坏技能跳过"),
]
TRANSITION_RIGHT = [
    ("单元", "成员 / 职责"),
    ("发现", "接口文档"),
    ("匹配", "任务环节"),
    ("装配", "协作流程"),
    ("隔离", "模块边界 + CI"),
]
TRANSITION_LINE = "机器侧解决“知识如何按需到达”，人侧解决“能力如何互补而不互相等待”。"

# ---------------------------------------------------------------------------
# 12. Team
# ---------------------------------------------------------------------------
TEAM_HEADER = "团队成员（按材料署名顺序）：张信哲、靳舒、朱轶笑｜指导教师：赵彦勇"
TEAM_CARDS = [
    ("后端 / 编排与检索",
     ["多智能体流水线", "混合检索", "代码沙箱"],
     "产出：流程跑通、可回退"),
    ("前端 / 学习中心数据链路",
     ["方案时间线", "学习中心数据", "交互与状态"],
     "产出：状态可见、可操作"),
    ("材料 / 说明书·视频·答辩",
     ["作品说明书", "演示视频", "答辩材料与口径"],
     "产出：工作可被理解、可被检验"),
]
TEAM_PROTOCOL = "分工不是分家：接口文档对齐；知识库各写一半、互相校对。"
TEAM_FOOTNOTE = "来源：答辩准备/q3_data.py C18–C19；团队 3 人。"

# ---------------------------------------------------------------------------
# 13. Collaboration protocol
# ---------------------------------------------------------------------------
COLLAB_HEAD = ["协作风险", "机制", "结果 / 证据"]
COLLAB_ROWS = [
    ["接口漂移", "接口文档 + 类型定义", "前端可在后端未完成时先按约定开发"],
    ["集成冲突", "主干 + 分支，提交前 CI：后端 lint + 单测；前端类型 + 格式检查",
     "两边都过才合"],
    ["内容质量", "知识库两人各写一半、互相校对", "交叉校对"],
    ["口径不一致", "统一事实口径：团队 3 人；数字只用实测", "答辩前对齐"],
]
COLLAB_QUOTE = "协议就是人的 frontmatter：先声明，再对接。"
COLLAB_CAPTION = "2026-08 历史截图（已遮挡）\n界面使任务状态可见，成为协作的共享上下文。"
COLLAB_FOOTNOTE = "来源：答辩准备/q3_data.py C18–C20；事实口径见答辩准备/fact_ledger.py。"

# ---------------------------------------------------------------------------
# 14. Synthesis
# ---------------------------------------------------------------------------
SYN_HEAD = ["维度", "机器技能", "人的分工", "同构点"]
SYN_ROWS = [
    ["能力单元", "SKILL.md", "成员职责", "都是可命名的单元"],
    ["如何被看见", "frontmatter", "接口文档与分工说明", "先声明，再使用"],
    ["如何匹配", "题型 × 角色", "任务环节", "按场景选择"],
    ["如何装配", "system prompt", "协作流程", "注入到执行上下文"],
    ["失败隔离", "跳过坏技能", "模块边界 + CI", "不让单点拖垮全局"],
    ["如何演进", "版本化、可测试", "交叉校对、复盘", "持续校正"],
]
SYN_QUOTE = (
    "同构不等于相同：机器技能可以复制和单测；人的能力只能靠文档、"
    "交叉校对与 CI 降低单点风险。"
)

# ---------------------------------------------------------------------------
# 15. Conclusion
# ---------------------------------------------------------------------------
CONCLUSIONS = [
    ("01", "技能的价值不在长度，而在可发现、可匹配、可装配、可隔离。"),
    ("02", "本项目的证据：7 个技能；优化题命中 5 个；单份正文 6000 上限；技能只改提示词；同时暴露了 3 类失效模式。"),
    ("03", "人的分工同构：3 条能力线；接口文档、CI、交叉校对；下一步把“人的默契”写成可检查的协议。"),
]
NEXT_STEPS = [
    "技能评测集：用 should-trigger / should-not-trigger 提示集测触发率。",
    "文档从代码/目录生成，减少“文档漂移”。",
    "把三人协作协议产品化（当前是单机单用户会话，尚未实现多人协作）。",
]
CLOSING = "机器技能与人际分工，都是把隐性能力变成显性接口。"
EVIDENCE = "7 技能 · 5 命中 · 6000 上限 · 3 人 · 11 节点"
SOURCES_LINE = (
    "来源：code.claude.com/docs/en/skills；platform.claude.com/docs/.../agent-skills/overview；"
    "Math_agent/docs/agent-skills.md；backend/app/skills/loader.py；答辩准备/q3_data.py"
    "（2026-11 访问/实测）。"
)

# ---------------------------------------------------------------------------
# Speaker notes
# ---------------------------------------------------------------------------
NOTES = {
    1: "开场只说主线：这份汇报不讨论模型参数，而讨论“能力如何被组织”。机器侧看 7 个技能怎么被选中，人侧看 3 个人怎么接上。两条线共享同一套组织原则；结构是先讲机制，再讲项目，最后讲人的分工。",
    2: "先给三个旧问题，避免把技能说成“更长的提示词”。技能是可发现、可匹配、可装配的单元；人的分工也遵循同一逻辑。这两个问题其实是同一个：能力单元怎么定义、怎么被发现。",
    3: "这一页只讲通用形态：目录、frontmatter、正文、按需加载。强调这是同一类机制，不是把本项目说成 Claude Code 的实现。",
    4: "这一页用五个相邻概念划边界。记住一句话：Skill 管知识按需到达，Hook 管事情必须发生，Subagent 管上下文别被淹没。如果听众只记一页，记这一页的边界。",
    5: "本项目参考的是 DSH 的 dsh-skill，与 Claude Code 同构但不同实现。五处差异里最关键的是规则匹配和 6000 字符上限。同构不等于相同，别把参考来源说成同一实现。",
    6: "7 个技能不是 7 个 agent。3 个建模技能都给 modeling，2 个图表技能给 solving 和 data_preprocessing。表格里的 priority 不是重要性排名，而是装配时的排序键。",
    7: "匹配分两层：planner 先按题型生成目录，各 agent 再按角色过滤。agent_role=None 表示不过滤，这个语义修正很关键。",
    8: "这是一条端到端测试任务的真实 plan 事件：优化题命中 5 个，未命中预测和评价。旧任务没有 skills 字段，不能把这条说成所有历史任务都有。注意这里说的是事件，不是界面截图。",
    9: "技能正文只追加到 system prompt，不改图拓扑和回退语义。6000 是单份正文的上限，当前 7 份最长 3593，没有触发。右侧条形图看单份；按角色拼起来，solving 和 data_preprocessing 各 5766，拼接小节本身没有总上限。",
    10: "三个真实教训：frontmatter 解析、角色过滤、文档漂移。对策是单测、回归、以代码为准；不要把“任务 completed”当作技能生效的证据。",
    11: "第 10 页的三类失效——frontmatter 解析、角色过滤、文档漂移——在人身上同样存在。所以第二部分不是类比修辞，而是同一个分析框架换对象。",
    12: "三个人按三种性质的工作分工：后端编排与检索、前端学习数据链路、材料与表达。分工的关键不是谁做什么，而是接口在哪里；不比较谁多谁少。卡片里只写职责，姓名统一放页眉，避免把分工变成排名。",
    13: "接口文档、CI、交叉校对、统一口径，是三个人的“协议”。协议让并行开发不互相等待，也让问题在合并前暴露。截图只证明界面结构，不证明技能标签。",
    14: "两条线同构：能力单元、发现方式、匹配方式、装配方式、失败隔离。差异在于机器可复制、可测试，人不可复制，只能靠文档和交叉校对。",
    15: "收束到一句话：把隐性能力变成显性接口。下一步三件事：技能评测集、文档从代码生成、把三人协作协议产品化。说完停两秒，不要急着翻页。",
}
