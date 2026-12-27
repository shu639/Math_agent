# ![MathModelAgent · 数学建模多智能体平台](./docs/assets/readme/cover.svg)

<p align="center">
  <a href="#快速开始"><strong>快速开始</strong></a>　·　
  <a href="#方案模式">方案模式</a>　·　
  <a href="#学习与训练">学习与训练</a>　·　
  <a href="#竞赛知识库">竞赛知识库</a>　·　
  <a href="#开发指南">开发指南</a>
</p>

**MathModelAgent** 是为数学建模竞赛团队设计的学习与解题平台。建模手、编程手和论文手可以按角色选课、做题。拿到赛题后，上传题目和数据，就能跟踪 7 个智能体的建模、求解和验证过程，导出图表与论文初稿。

**无需 API Key** 即可阅读 [61 个学习单元](./backend/app/learning/unit_content.py)、练习 [183 道选择题](./backend/app/learning/quiz_data/)、检索 [157 条建模资料](./backend/knowledge_base/)。AI 答疑与方案生成需要配置模型。

## 选择版本

**完整版**适合从学习建模方法、训练到参赛解题的全过程。需要学习中心、练习、成长档案或独立对话时，请使用当前主分支。

**论文版**适合已有题目和数据、想直接建模并导出论文的团队。仅保留论文工作台（方案模式）与知识库，不含学习中心或独立对话。可与完整版分开安装。

[下载论文版 Windows x64 安装包](https://github.com/zhang66633/Math_agent/releases/download/paper-v1.0.0/MathModelAgent-Paper-Setup-1.0.0-x64.exe) · [发布说明与 SHA-256](https://github.com/zhang66633/Math_agent/releases/tag/paper-v1.0.0)

安装包未签名，请先核对来源与校验值。双击安装后，从桌面打开 **MathModelAgent-Paper**，浏览器会自动进入论文工作台。无需另装 Python 或 Node.js。内置知识库可直接浏览和关键词检索。生成方案前，请在侧栏 **API Keys** 配置模型和密钥，再输入题目并上传附件。向量检索需另配向量模型。建模代码在本机运行，请仅使用可信材料。

## 方案模式

**每辆摆渡车限乘 20 人，A 站有 30 人，B 站有 40 人。怎样安排车辆和路线最省钱？**

在「论文工作台 → 方案」中输入题目，附上站点距离和费用表。下图记录了这道景区调度题从求解转入**验证分析**的时刻。中间是两种求解方法，右侧可以查看执行进度和已生成的图表。

![景区摆渡车调度方案，求解器建立车辆路径模型，检验员开始检查模型假设，右侧展示执行进度和图表](./docs/assets/readme/solution.jpg)

### 七个智能体如何协作

系统先识别题型、检索相关方法并制定计划，再按任务需要调用智能体。比如，一条路线即使成本很低，也可能违反载客量限制。检验发现问题时，流程可以带着原因回到建模环节重新求解。

![典型方案流程，从分析题目、建立模型、预处理数据、编程求解到检验模型、导出结果和撰写论文，检验未通过时可返回建模](./docs/assets/readme/workflow.svg)

- **讨论思路**时，在「对话」中追问一辆车停靠多个站点会怎样改变约束。智能体可以查方法卡、做符号计算或执行 Python 代码。
- **整理成果**时，在「方案」中导出 Markdown 或 Word 论文，下载生成的 Excel、CSV 文件或 ZIP 结果包。论文也可以通过浏览器打印为 PDF。

<details>
<summary><strong>用一道无需附件的例题试跑方案模式</strong></summary>

配置模型后，将下面的题目复制到「方案」。这道题来自学习工位，可以把求解结果和下一节的例题对照起来看。

```text
工厂每周有 9 小时机加工时间、8 小时装配时间。
每件 A 需要机加工 1 小时、装配 2 小时，利润 3 万元。
每件 B 需要机加工 3 小时、装配 1 小时，利润 5 万元。
请建立线性规划模型，用 Python 求出利润最大的生产计划。
画出可行域，标出最优解，并逐项核对工时约束。
```

</details>

## 学习与训练

### 看懂封面上的最优解

封面的橙点来自「学习工位 → 建模手 → 线性规划与单纯形法」中的[生产计划例题](./backend/knowledge_base/methods/优化/linear_programming.yaml)。工厂每周只有 9 小时机加工时间、8 小时装配时间，两种产品各生产多少件最赚钱？

**A 做 3 件，B 做 2 件，周利润为 19 万元。** 两道工序分别用去 3 + 3 × 2 = 9 小时和 2 × 3 + 2 = 8 小时。想知道为什么最优解落在这里，选中推导中的文字，点「问 AI」继续追问。

![学习工位中的生产计划例题，展示决策变量、目标函数和约束，选中文字后出现问 AI 按钮](./docs/assets/readme/lesson.png)

### 换一组约束，再做一次

在「训练场」搜索 **图解法**。这道题仍然要最大化同一个利润函数，但工时限制变了。选项 A 满足所有约束，为什么还会判错？

![训练场第 8 题，选项 A 的目标值为 27，选项 B 达到 36，答题后可查看解析或询问 AI](./docs/assets/readme/quiz.png)

选项 A 只能得到 27，选项 B 能达到 36。答错的题会进入**错题本**，重做答对后自动移除。「成长档案」记录正确率、学习日历和勋章。

<details>
<summary><strong>按队内分工选课</strong> · 建模手 38 个单元，编程手 13 个单元，论文手 10 个单元</summary>

| 角色 | 可以从哪些主题开始 | 配套练习 |
| --- | --- | ---: |
| 建模手 | 线性规划、时间序列、层次分析法、图论、微分方程 | 114 题 |
| 编程手 | Pandas 数据清洗、SciPy 优化求解、Matplotlib 绘图 | 39 题 |
| 论文手 | 摘要与结构、图表设计、模型评价、LaTeX 排版 | 30 题 |

在「学习工位」右上角切换角色，沿技能树选择单元。学习记录和答题表现会影响掌握度与复习建议。详见[学习系统设计](./docs/learning-system.md)。

</details>

## 竞赛知识库

在「知识库」搜索 **蔬菜**，可以同时找到 2023 年国赛 C 题和对应的论文拆解。先看题目要求预测什么、优化什么，再对照论文里的销量预测与定价方法。

![知识库中的 2023 年国赛 C 题，展示蔬菜补货与定价的问题背景、四项求解目标和关联论文数量](./docs/assets/readme/knowledge.png)

仓库内置 **157 条**资料，包含 [81 张方法卡](./backend/knowledge_base/methods/)、[41 道竞赛真题](./backend/knowledge_base/problems/)、[32 篇论文拆解](./backend/knowledge_base/papers/)和 [3 套框架模板](./backend/knowledge_base/templates/)。带有学习单元的卡片可以直接跳到对应课程。

<details>
<summary><strong>查看这道国赛题的一次运行记录</strong> · 2023 年 C 题「蔬菜类商品的自动定价与补货决策」</summary>

团队在[这次演示](./docs/defense-demo.md)中上传了 11 个数据附件。任务在验证阶段返回建模环节，重新求解后生成了 4 张图、12 个 CSV 文件和论文初稿。

可以先读[题目与评阅要点](./backend/scripts/testset/2023_C_vegetable_pricing.md)，再对照[论文拆解](./backend/knowledge_base/papers/国赛/2023C_vegetable_pricing.yaml)。仓库不含这次演示的原始附件，复现数值结果需要另行准备比赛数据。

</details>

## 快速开始

### 方式一：Windows 绿色便携版（推荐，免装环境）

前往 [Releases 页面](https://github.com/zhang66633/Math_agent/releases) 下载 `MathModelAgent-windows-x64-*.zip`，**完整解压**后双击 `Start.bat`，等待几秒后浏览器会自动打开平台。无需安装 Python、Node.js 或 pnpm，也不用执行终端命令。

### 方式二：从源码运行

准备 **Python 3.11+**、**Node.js 22** 和 **pnpm 10**。后两项与[持续集成环境](./.github/workflows/ci.yml)一致。未安装 pnpm 时，可运行 `npm install -g pnpm@10`。

```bash
git clone https://github.com/zhang66633/Math_agent.git
cd Math_agent
python start.py install
python start.py
```

打开 [http://localhost:5174](http://localhost:5174)。Windows 安装完成后也可双击 `start.bat`。如果系统使用 `python3` 命令，请将上面的 `python` 换成 `python3`。停止服务可运行 `python start.py stop`。

| 第一次想体验什么 | 操作 |
| --- | --- |
| 不用 Key 试学 | 以访客身份打开[生产计划例题所在单元](http://localhost:5174/learn/modeler_lp_01)，再去[训练场](http://localhost:5174/practice)搜索「图解法」 |
| AI 答疑或建模 | 在首页粘贴 DeepSeek 等服务商的 API Key，点击「激活 Key」，进入[对话](http://localhost:5174/chat)或[方案](http://localhost:5174/solution) |
| 知识库语义检索 | 在 [API Keys](http://localhost:5174/apikeys) 单独添加支持向量接口的 Key，选择「向量（知识库）」。未配置时仍可使用关键词检索 |

<details>
<summary><strong>安装选项、数据存储与常见问题</strong></summary>

- **一键安装**会创建 `.venv`、安装前后端依赖，并在首次安装时根据 [环境配置示例](./backend/.env.example) 生成 `backend/.env`。后端接口文档位于 [http://127.0.0.1:8002/docs](http://127.0.0.1:8002/docs)。
- **附件上传**支持 CSV、Excel、Parquet、PDF、DOCX 等格式，单文件上限 20 MB。支持的扩展名见[上传接口](./backend/app/api/files.py)。
- **本地数据**保存在后端的 `backend/data/`，包括任务、对话、学习记录、上传文件和页面配置的 Key。访客共享默认数据空间。调用外部模型时，请注意发送给服务商的题目与数据内容。
- **代码执行**默认使用子进程，仅用于可信输入。已安装 Docker 时，可用 `python start.py install --docker` 构建沙箱镜像。运行环境与反向代理配置见[部署指南](./docs/deploy-cloud.md)。
- **向量索引**缺失时，后端启动会尝试在后台构建。配置好向量服务后，贡献者也可在「知识库 → 管理知识」中重建索引。

</details>

<details>
<summary><strong>手动安装与分开启动前后端</strong> · Linux / macOS</summary>

在仓库根目录打开两个终端。先启动后端，首次运行时复制环境配置，并将 `JWT_SECRET` 改为随机值。

```bash
cd backend
cp -n .env.example .env
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[ocr,search,export]"
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```

在另一个终端启动前端。

```bash
cd frontend
pnpm install
pnpm dev
```

`ocr`、`search` 和 `export` 是可选依赖，分别补充扫描版 PDF 识别、搜索和 Word 公式转换能力。具体依赖见 [pyproject.toml](./backend/pyproject.toml)。

</details>

## 开发指南

前端使用 **Vue 3、TypeScript、Vite 和 Pinia**，后端使用 **FastAPI、LangGraph 和 LangChain**。对话通过 SSE 流式返回，方案任务通过 WebSocket 推送进度。单机开发可使用 SQLite、JSON 和内置的 fakeredis 回退机制。

| 想了解的功能 | 从这里读代码 |
| --- | --- |
| 方案如何决定下一步 | [工作流](./backend/app/core/workflow.py)包含分类、检索、规划、7 个[智能体节点](./backend/app/core/agent_registry.yaml)和响应格式化，共 11 个节点。[路由逻辑](./backend/app/core/router.py)处理计划与回退 |
| 模型如何计算和写作 | [数学工具](./backend/app/tools/math_tools.py)使用 SymPy 和 CVXPY，[沙箱](./backend/app/sandbox/)执行 Python，[写作节点](./backend/app/core/agents/writing.py)按大纲分章生成、补写摘要并审校 |
| 方法卡如何被检索 | [混合检索](./backend/app/knowledge/retriever.py)结合关键词、标签和向量，使用 RRF 融合与 MMR 重排 |
| 如何添加课程与题目 | [学习单元](./backend/app/learning/unit_content.py)组织课程，[题库示例](./backend/app/learning/quiz_data/EXAMPLES.md)说明题目格式 |
| 如何修改页面与交互 | [页面](./frontend/src/pages/) · [组件](./frontend/src/components/) · [状态管理](./frontend/src/stores/) · [API 调用](./frontend/src/apis/) |

[文档索引](./docs/README.md) · [智能体与技能](./docs/agent-skills.md) · [开发计划](./PLAN.md) · [协作规则](./RULES.md) · [提交反馈](https://github.com/zhang66633/Math_agent/issues)
