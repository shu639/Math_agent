"""任务与编排器路由 — create/get/cancel 任务 + 后台编排器。"""

import asyncio
import logging
import re
import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import FileResponse

from ..auth import GitHubUser, get_current_user, resolve_user_id
from ..config import get_settings
from ..core.node_helpers import _pub_event
from ..services.session import get_session_manager
from .apikeys import _resolve_user_id, get_active_api_key
from .schemas.request import CreateTaskRequest
from .schemas.response import MessageResponse, TaskResponse

logger = logging.getLogger(__name__)

tasks_router = APIRouter()

# 后台任务的强引用集合。asyncio.create_task 的返回值**必须**被持有：
# 事件循环只持弱引用，fire-and-forget 的 Task 会在开始执行前被 GC 回收
# （Python 官方文档明确警告）。2026-10-14 实测：服务跑了 50 分钟后，
# 31 个任务全部卡在 status=running / messages=0，编排器线程从未启动——
# 正是这个原因。完成后自动 discard，不会无限增长。
_background_tasks: set[asyncio.Task] = set()


def _spawn_background(coro) -> asyncio.Task:
    """创建后台任务并持有强引用，防止被 GC 回收。"""
    task = asyncio.create_task(coro)
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)
    return task


def _owned_task_or_404(task_id: str, owner: str) -> dict:
    """按属主取任务，不存在/不属于本人一律 404。

    审计 2026-10 P0：此前整组 tasks 路由注入了 user 却从不使用，
    无鉴权即可读/取消他人任务。统一收口到这里，别再绕过。
    """
    task = get_session_manager().get_owned(task_id, owner)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


# 任务终态：处于这些状态时取消没有意义（回 409 而不是假装成功）
_TERMINAL_TASK_STATUSES = frozenset({"completed", "error", "cancelled"})


# ── 附件内容提取（方案模式把上传的题目/数据文件读进问题上下文）────────

# 单个文件提取内容的上限（字符），避免超大文件撑爆上下文
_MAX_FILE_CHARS = 50000


def _extract_attachment_text(file_id: str, filename: str) -> str:
    """按扩展名提取已上传附件的文本内容。失败时返回提示信息而非抛错。"""
    settings = get_settings()
    uploads_dir = settings.project_root / "data" / "uploads"
    matches = list(uploads_dir.glob(f"{file_id}.*"))
    if not matches:
        return f"（附件 {filename} 未找到）"
    path = matches[0]
    suffix = path.suffix.lower()

    try:
        data = path.read_bytes()

        if suffix == ".pdf":
            # 解析函数定义在 knowledge_search_routes（god-files 拆分后迁移），
            # 从 knowledge_routes 导入会 ImportError 且被 except 静默吞掉
            from .knowledge_search_routes import _extract_pdf_text

            text = _extract_pdf_text(data)
        elif suffix == ".docx":
            from .knowledge_search_routes import _extract_docx_text

            text = _extract_docx_text(data)
        elif suffix == ".parquet":
            # 2026-10-14 补：.parquet 进了上传白名单，附件摘要也要能读。
            # 注意这条必须挂在**外层**链上——曾经误嵌进下面 xlsx/csv 那一支的
            # 内部，而 .parquet 不在那个元组里，整块被跳过、掉进 else 把二进制
            # 解成乱码灌进 LLM 上下文。
            import io as _io

            import pandas as pd

            # 表格最多展示行数：与 xlsx/csv 分支同一套截断策略
            _MAX_DF_ROWS = 100

            def _df_to_text(df, title: str = "") -> str:
                shape = f"{df.shape[0]} 行 × {df.shape[1]} 列"
                head = f"{title}【{shape}】" if title else f"【{shape}】"
                truncated = df.shape[0] > _MAX_DF_ROWS
                df_show = df.head(_MAX_DF_ROWS) if truncated else df
                try:
                    table = df_show.to_markdown(index=False)
                except Exception:
                    table = df_show.to_csv(index=False)
                tail = (
                    f"\n…（共 {df.shape[0]} 行，仅展示前 {_MAX_DF_ROWS} 行）"
                    if truncated
                    else ""
                )
                return f"{head}\n{table}{tail}"

            df = pd.read_parquet(_io.BytesIO(data))
            text = _df_to_text(df, title=filename)
        elif suffix in (".xlsx", ".xls", ".csv", ".tsv"):
            import io as _io

            import pandas as pd

            # 表格最多展示行数：超限截断并保留形状信息，避免大表撑爆上下文
            _MAX_DF_ROWS = 100

            def _df_to_text(df, title: str = "") -> str:
                """结构化输出：标题 + 形状（行×列）+ 前 N 行 markdown 表 + 截断提示。"""
                shape = f"{df.shape[0]} 行 × {df.shape[1]} 列"
                head = f"{title}【{shape}】" if title else f"【{shape}】"
                truncated = df.shape[0] > _MAX_DF_ROWS
                df_show = df.head(_MAX_DF_ROWS) if truncated else df
                try:
                    table = df_show.to_markdown(index=False)
                except Exception:
                    table = df_show.to_csv(index=False)
                tail = (
                    f"\n…（共 {df.shape[0]} 行，仅展示前 {_MAX_DF_ROWS} 行）"
                    if truncated
                    else ""
                )
                return f"{head}\n{table}{tail}"

            if suffix in (".csv", ".tsv"):
                sep = "\t" if suffix == ".tsv" else ","
                df = pd.read_csv(
                    _io.StringIO(data.decode("utf-8", errors="replace")),
                    sep=sep,
                )
                text = _df_to_text(df, title=filename)
            else:
                xls = pd.ExcelFile(_io.BytesIO(data))
                parts = []
                for sheet in xls.sheet_names:
                    df = pd.read_excel(xls, sheet_name=sheet)
                    parts.append(_df_to_text(df, title=f"工作表「{sheet}」"))
                text = "\n\n".join(parts)
        else:
            # txt / md / json / py / dat 等按文本读
            for enc in ("utf-8", "gbk", "gb2312", "latin-1"):
                try:
                    text = data.decode(enc)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                text = data.decode("utf-8", errors="replace")

        text = (text or "").strip()
        if len(text) > _MAX_FILE_CHARS:
            text = text[:_MAX_FILE_CHARS] + f"\n…（内容过长，已截断至 {_MAX_FILE_CHARS} 字符）"
        return text or "（附件无可提取文本）"
    except HTTPException as e:
        return f"（附件 {filename} 解析失败: {e.detail}）"
    except Exception as e:  # noqa: BLE001
        logger.exception("附件提取失败 %s", filename)
        return f"（附件 {filename} 解析失败: {e}）"


def _build_problem_with_attachments(problem: str, files: list) -> str:
    """把附件内容拼接进问题描述，供分类/建模/求解各节点使用。"""
    if not files:
        return problem
    parts = [problem]
    for f in files:
        content = _extract_attachment_text(f.file_id, f.filename)
        parts.append(f"\n\n## 附件：{f.filename}\n{content}")
    return "".join(parts)


# ── Tasks ────────────────────────────────────────────────────────


@tasks_router.post("/tasks", response_model=TaskResponse)
async def create_task(
    req: CreateTaskRequest,
    background_tasks: BackgroundTasks,
    user: GitHubUser | None = Depends(get_current_user),
):
    """创建建模任务，后台启动编排器。"""
    # 检查是否有可用的 API Key（读 apikeys.json 文件 IO，不占主循环）
    # key_uid 走 apikeys 命名空间：访客桶是 "guest"（存量 apikeys.json 的钥匙都挂在那），
    # 与任务/会话/学习数据命名空间的访客桶 "default" 不是同一个字面量——别混用。
    key_uid = _resolve_user_id(user=user)
    active_key = await asyncio.to_thread(get_active_api_key, key_uid)
    if not active_key:
        raise HTTPException(
            status_code=400,
            detail="请先在侧栏「API Keys」中配置你的 API Key，然后再提交任务。",
        )

    session_mgr = get_session_manager()
    # 把上传附件（题目PDF/数据Excel等）的内容提取进问题上下文，
    # 否则分类节点只能看到用户输入的一句话，无法理解题目。
    # PDF/Excel 解析是重 IO+CPU，同样丢线程池
    full_problem = await asyncio.to_thread(
        _build_problem_with_attachments, req.problem, req.files
    )
    # owner 落库：没有它，后续所有读/取消都无法按用户隔离（审计 P0-1）。
    # 必须用任务命名空间的 resolve_user_id（访客 → "default"，与 session.py 的
    # DEFAULT_TASK_OWNER 及所有读取方一致）。曾错用 apikeys 的 _resolve_user_id
    # （访客 → "guest"），导致每个匿名任务一经创建就 404——访客是本站默认形态
    # （登录限项目贡献者），等于整个方案模式对真实用户不可用。
    owner = resolve_user_id(user)
    task = session_mgr.create(problem=full_problem, mode=req.mode, owner=owner)
    task_id = task["task_id"]

    # 文件区：记录用户上传的附件（供前端文件区展示与下载）
    for f in req.files:
        session_mgr.add_artifact(
            task_id,
            {
                "type": "uploaded",
                "name": f.filename,
                "url": f"/api/files/{f.file_id}",
            },
        )

    # 初始化工作记忆（问题状态文档 + 检查点目录）
    # mkdir/write_text 属磁盘 IO，与上面同理不占主循环
    from app.services.working_memory import WorkingMemory

    await asyncio.to_thread(WorkingMemory(task_id).init_session, full_problem)

    # 在独立线程中运行编排器（节点含同步阻塞调用 llm.invoke / subprocess），
    # 以免阻塞事件循环导致 HTTP 响应体无法刷新、WS 进度卡住。
    # 必须走 _spawn_background 持有强引用——直接 asyncio.create_task 的 Task
    # 会被 GC 回收，表现为「任务建成功但永远 running、0 条消息」。
    _spawn_background(
        asyncio.to_thread(_run_orchestrator_sync, task_id, full_problem, req.mode, key_uid)
    )

    return TaskResponse(**task)


@tasks_router.get("/tasks/{task_id}/status")
async def get_task_status(task_id: str, user: GitHubUser | None = Depends(get_current_user)):
    """查询方案模式任务的执行进度（用于断点续做判断）。

    返回:
      - completed_stages: 已完成的阶段列表
      - latest_stage: 最新完成的阶段
      - resume_stage: 下一步应执行的阶段（None 表示已完成）
      - is_active: 是否有未完成的任务
      - problem_doc: 问题状态文档（由各阶段检查点确定性拼装，无 LLM 调用）
    """
    # 先校验属主再碰 WorkingMemory——否则 task_id 可被遍历探测他人进度
    _owned_task_or_404(task_id, resolve_user_id(user))
    from app.services.working_memory import WorkingMemory

    wm = WorkingMemory(task_id)
    return {
        "task_id": task_id,
        "completed_stages": wm.get_completed_stages(),
        "latest_stage": wm.get_latest_stage(),
        "resume_stage": wm.get_resume_stage(),
        "is_active": wm.is_active(),
        "problem_doc": wm.get_problem_doc(),
    }


@tasks_router.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str, user: GitHubUser | None = Depends(get_current_user)):
    task = _owned_task_or_404(task_id, resolve_user_id(user))
    return TaskResponse(**task)


@tasks_router.get("/tasks/{task_id}/messages", response_model=list[MessageResponse])
async def get_task_messages(task_id: str, user: GitHubUser | None = Depends(get_current_user)):
    task = _owned_task_or_404(task_id, resolve_user_id(user))
    return [MessageResponse(**m) for m in task.get("messages", [])]


@tasks_router.get("/tasks/{task_id}/files")
async def get_task_files(task_id: str, user: GitHubUser | None = Depends(get_current_user)):
    """任务文件区：上传的附件 + 生成的图表/结果文件。"""
    task = _owned_task_or_404(task_id, resolve_user_id(user))
    return {"task_id": task_id, "files": task.get("artifacts", [])}


@tasks_router.get("/tasks/{task_id}/events")
async def get_task_events(
    task_id: str,
    after: int = Query(0, ge=0, description="跳过前 N 条事件（增量回放）"),
    limit: int = Query(500, ge=1, le=2000, description="返回条数上限"),
    user: GitHubUser | None = Depends(get_current_user),
):
    """回放任务的持久化事件流（协议 v2.1）。

    事件按发生顺序写入 data/task_events/{task_id}.jsonl（node_start / node_end /
    plan / tool_call / tool_result / code_exec / task_end）。前端进会话时调用本端点
    恢复进度视图（dsh 式 session-projection 回放），配合 WS 实时事件使用。
    """
    _owned_task_or_404(task_id, resolve_user_id(user))
    from app.core.node_helpers import read_task_events

    events, total = read_task_events(task_id, after=after, limit=limit)
    return {
        "task_id": task_id,
        "events": events,
        "total": total,
        "after": after,
        "has_more": after + len(events) < total,
    }


@tasks_router.post("/tasks/{task_id}/cancel")
async def cancel_task(task_id: str, user: GitHubUser | None = Depends(get_current_user)):
    # cancel 含 sessions.json 全量落盘——绝不能在主循环线程里同步做
    # （曾与编排器线程争锁一起把事件循环堵死，所有请求 60s 无响应）
    # owner 校验前移，避免未授权方探知 task_id 是否存在（审计 2026-10 P0-1）
    uid = resolve_user_id(user)
    task = get_session_manager().get_owned(task_id, uid)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    # 终态任务再取消没有意义：此前恒返 200「任务已取消」，前端会把一个已完成的
    # 任务显示成「已取消」，状态是骗人的。改 409，让调用方能区分（审计 2026-10 P3）。
    if task.get("status") in _TERMINAL_TASK_STATUSES:
        raise HTTPException(
            status_code=409,
            detail=f"任务已处于终态（{task.get('status')}），无需取消",
        )
    success = await asyncio.to_thread(get_session_manager().cancel, task_id, uid)
    if not success:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"success": True, "message": "任务已取消"}


def _cleanup_task_data(task_id: str) -> list[str]:
    """删掉任务在磁盘上的全部产物。返回实际清掉的目录/文件清单。

    漏一个都算没删干净——2026-10-14 实测：只删 sessions.json 记录时，
    task_files/ 下 30 个目录、task_events/ 下 31 个 jsonl、sessions/ 下
    50 个工作记忆目录全都留着，sessions.json 已涨到 3.89 MB 且只增不减。
    """
    import shutil

    settings = get_settings()
    root = settings.project_root / "data"
    targets = [
        ("task_files", root / "task_files" / task_id),
        ("task_events", root / "task_events" / f"{task_id}.jsonl"),
        ("sessions", root / "sessions" / task_id),
    ]
    cleaned = []
    for label, p in targets:
        try:
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=True)
                cleaned.append(label)
            elif p.is_file():
                p.unlink(missing_ok=True)
                cleaned.append(label)
        except Exception:
            logger.warning("清理任务产物失败 %s", p, exc_info=True)
    return cleaned


@tasks_router.delete("/tasks/{task_id}")
async def delete_task(task_id: str, user: GitHubUser | None = Depends(get_current_user)):
    """删除任务及其全部落盘产物。

    2026-10-14 补：此前 /api/tasks 只有 GET/POST，**任务只能增不能删**，
    sessions.json 与三个数据目录只增不减（实测已积 31 个僵死任务、
    3.89 MB）。前端「删除会话」删的只是 conversation，与任务无关。

    顺序：先取消（在跑的任务要先让编排器停，否则它会在删完后继续写产物）→
    清磁盘 → 删记录。三步都走线程池，不占事件循环。
    """
    uid = resolve_user_id(user)
    if not get_session_manager().get_owned(task_id, uid):
        raise HTTPException(status_code=404, detail="任务不存在")

    # 终态任务无需取消，但运行中的必须先停，否则编排器随后又会写回产物
    task = get_session_manager().get_owned(task_id, uid)
    if task and task.get("status") not in _TERMINAL_TASK_STATUSES:
        await asyncio.to_thread(get_session_manager().cancel, task_id, uid)

    cleaned = await asyncio.to_thread(_cleanup_task_data, task_id)
    deleted = await asyncio.to_thread(get_session_manager().delete, task_id, uid)
    if not deleted:
        raise HTTPException(status_code=404, detail="任务不存在")

    logger.info("任务已删除 %s，清理产物 %s", task_id, cleaned)
    return {"success": True, "task_id": task_id, "cleaned": cleaned}


@tasks_router.get("/tasks", response_model=list[TaskResponse])
async def list_tasks(user: GitHubUser | None = Depends(get_current_user)):
    # 只列本人的任务。此前本路由无鉴权且返回全量，等同于把所有用户的
    # 赛题原文和 Agent 产出公开（审计 2026-10 P0-1）。
    return [TaskResponse(**t) for t in get_session_manager().list_for_owner(resolve_user_id(user))]


# ── Background orchestrator runner ────────────────────────────────


def _run_orchestrator_sync(task_id: str, problem: str, mode: str, user_id: str = "guest"):
    """在线程池中运行的同步入口（节点含阻塞调用，必须脱离事件循环）。"""
    try:
        # 子线程中 asyncio.run() 默认不创建 ThreadPoolExecutor，
        # 导致 langgraph 内部的 run_in_executor 调用失败。
        import concurrent.futures

        loop = asyncio.new_event_loop()
        loop.set_default_executor(concurrent.futures.ThreadPoolExecutor(max_workers=4))
        asyncio.set_event_loop(loop)
        loop.run_until_complete(_run_orchestrator(task_id, problem, mode, user_id))
    except Exception:
        import traceback

        with open("_orch_error.log", "a", encoding="utf-8") as f:
            f.write(f"\n=== {task_id} ===\n")
            traceback.print_exc(file=f)


async def _run_orchestrator(task_id: str, problem: str, mode: str, user_id: str = "guest"):
    """在后台运行 LangGraph 编排器。"""
    try:
        import shutil

        from app.core.nodes import TaskCancelledError, _is_cancelled
        from app.core.state import create_initial_state
        from app.core.workflow import get_orchestrator

        # 获取该用户的活跃 API Key
        active_key = get_active_api_key(user_id)

        orchestrator = get_orchestrator()

        # ── 把上传的附件接入 state（2026-10-14 修复，此前是死路）──
        # 缺陷：create_initial_state 从来没收 data_files / data_files_dir，而
        #   - KB 侧 38 道题的 data_files 全是 [] → retrieve_knowledge 也填不上；
        #   - nodes.py 还刻意不给自定义题挂 data_files（怕误挂别人的数据集）。
        # 结果两个字段恒为空，连带三处后果：
        #   ① data_preprocessing_agent 的跳过条件恒为真 → 该 agent 是死代码；
        #   ② solving agent 的提示词走 else 分支，被告知「没有预挂载数据文件，
        #      请构造模拟数据」→ 用户上传的真实附件只有前 100 行被内联进题面文本，
        #      沙箱里根本读不到，模型转而编数据；
        #   ③ data_files_dir 为空 → RunCodeTool 的自动挂载不触发。
        # 修法：按 task 的 uploaded 附件，复制到该任务自己的 _inputs 目录，
        # 同时填 data_files（元数据）与 data_files_dir（自动挂载路径）。
        session_mgr = get_session_manager()
        settings = get_settings()
        task_rec = session_mgr.get(task_id) or {}
        inputs_dir = settings.project_root / "data" / "task_files" / task_id / "_inputs"
        uploaded: list[dict] = []
        for a in task_rec.get("artifacts") or []:
            if a.get("type") != "uploaded":
                continue
            name = a.get("name") or ""
            fid = (a.get("url") or "").rsplit("/", 1)[-1]
            if not name or not fid:
                continue
            uploaded.append({"file_id": fid, "filename": name, "size": a.get("size", 0)})
            # 复制进任务输入目录，使 RunCodeTool 的 data_files_dir 自动挂载生效。
            # 用子目录而不是 task_files/{id}/ 本身——后者还要放图表/CSV 输出，
            # 混在一起会被后续 run_code 的自动挂载反复拷进沙箱。
            try:
                src_matches = list(
                    (settings.project_root / "data" / "uploads").glob(f"{fid}.*")
                )
                if src_matches:
                    inputs_dir.mkdir(parents=True, exist_ok=True)
                    dst = inputs_dir / name
                    if not dst.exists():
                        shutil.copy2(src_matches[0], dst)
            except Exception:
                logger.warning("暂存任务附件失败 %s", name, exc_info=True)

        state = create_initial_state(
            problem_raw=problem,
            mode=mode,
            session_id=task_id,
            api_key_config=active_key,
            data_files=uploaded,
            data_files_dir=str(inputs_dir) if uploaded else "",
        )
        if uploaded:
            logger.info("任务 %s 接入 %d 个上传附件", task_id, len(uploaded))

        # 流式运行 — 每个节点完成后立即写入进度消息
        # （进度事件的 Redis 发布 + JSONL 落盘统一由节点侧 _pub_event 负责，
        #   编排循环不再二次发布——见下方注释）

        node_meta = {
            "classify_problem": ("问题分类", "识别问题类型与复杂度"),
            "retrieve_knowledge": ("知识检索", "检索建模知识库"),
            "plan_execution": ("计划制定", "规划执行步骤"),
            "analysis_agent": ("问题分析", "深入剖析题意"),
            "modeling_agent": ("模型构建", "建立数学模型"),
            "solving_agent": ("求解计算", "编写并执行求解代码"),
            "verification_agent": ("验证分析", "检验模型鲁棒性"),
            "writing_agent": ("论文写作", "生成竞赛论文"),
            "format_response": ("整合输出", "汇总最终结果"),
        }

        # node_name → 从 node_output 中取摘要的字段映射
        # 把"做了什么"摘要推给前端聊天面板，让用户看到每个 Agent 实际产出
        node_output_fields = {
            "analysis_agent": "analysis_output",
            "modeling_agent": "model_output",
            "solving_agent": "solving_output",
            "verification_agent": "verification_output",
            "writing_agent": "writing_output",
        }

        def _make_summary(node_name: str, node_output: dict) -> str:
            """从 node_output 中抽取该 Agent 的实际产出摘要（首 800 字）。

            保留换行（列表/表格在 thinking 块里能按 Markdown 渲染），
            只去掉前导标题井号；旧实现把 \\s+ 压成空格，思考块格式尽毁。
            """
            field = node_output_fields.get(node_name)
            if not field:
                return ""
            text = str(node_output.get(field) or "").strip()
            if not text:
                return ""
            text = re.sub(r"^#+\s+", "", text, flags=re.MULTILINE)
            # 压掉 3+ 连续换行为两行（保留列表结构），不触碰行内空白
            text = re.sub(r"\n{3,}", "\n\n", text)
            return text[:800].strip()

        messages = []
        # 累积完整状态：updates 模式每个 chunk 只含当前节点返回的字段，
        # 逐块 update 合并才能得到完整 final state——否则只保留最后一块，
        # analysis/model/solving/verification 输出全部存成空串
        final_state = dict(state)

        async for chunk in orchestrator.astream(
            state, {"recursion_limit": 50}, stream_mode="updates"
        ):
            # 取消检查：任务被取消则提前退出编排器（节点入口另有检查）
            if _is_cancelled(task_id):
                raise TaskCancelledError(task_id)
            for node_name, node_output in chunk.items():
                stage, desc = node_meta.get(node_name, (node_name, f"执行: {node_name}"))
                summary = _make_summary(node_name, node_output) if node_output else ""

                # 构造更具体的聊天消息：标题 + 描述 + 摘要
                if summary:
                    content = f"[{stage}] {desc}\n\n{summary}{'…' if len(str(node_output.get(node_output_fields.get(node_name, ''), ''))) > 800 else ''}"
                else:
                    content = f"[{stage}] {desc}…"

                progress_msg = {
                    "id": str(uuid.uuid4())[:8],
                    "msg_type": "system",
                    "type": "info",
                    "content": content,
                    "agent_type": node_name.replace("_agent", "").replace("_", ""),
                    "created_at": None,
                }
                messages.append(progress_msg)
                session_mgr.update(task_id, messages=messages)
                # 注意：这里**不再**向 Redis 二次发布 node_end —— 节点本体
                # （nodes.py）已发布带完整 data（summary/images_count 等）的
                # node_end 事件并落盘回放日志；编排循环再发一份会导致前端
                # 每个节点出现两个完成气泡，solving 的重复气泡 thinking 里
                # 带 /api/images/ 链接被 Markdown 渲染 → 图表重复出现
                # （审查 P0-1）。本循环只负责 REST messages 持久化。
                # messages 字段是各节点的增量列表，单独累积；
                # 其余字段直接 update（后写覆盖先写，各节点字段互不重叠）
                if node_output:
                    if node_output.get("messages"):
                        final_state.setdefault("messages", [])
                        final_state["messages"].extend(node_output["messages"])
                    final_state.update(
                        {k: v for k, v in node_output.items() if k != "messages"}
                    )

        result = final_state

        # 追加 agent 的详细信息到进度消息后面
        for msg in result.get("messages", []):
            messages.append(
                {
                    "id": str(uuid.uuid4())[:8],
                    "msg_type": msg.__class__.__name__.replace("Message", "").lower(),
                    "content": str(msg.content)[:500] if msg.content else None,
                    "created_at": None,
                }
            )

        session_mgr = get_session_manager()
        session_mgr.update(
            task_id,
            status="completed",
            final_response=result.get("final_response", ""),
            writing_output=result.get("writing_output", ""),
            analysis_output=result.get("analysis_output", ""),
            model_output=result.get("model_output", ""),
            solving_output=result.get("solving_output", ""),
            verification_output=result.get("verification_output", ""),
            messages=messages,
        )

        # 情景记忆：保存本次建模经验，供下次类似题召回
        try:
            from app.services.episodic_memory import EpisodicMemory

            em = EpisodicMemory()
            em.save(
                session_id=task_id,
                problem_raw=problem,
                problem_type=result.get("problem_type", ""),
                final_output=result.get("final_response", "") or result.get("writing_output", ""),
            )
        except Exception:
            pass  # 情景记忆不阻塞任务完成

        # 通知前端任务结束。
        # final_response 可能很长（论文含 LaTeX 全章），不在 WS payload 里塞全文：
        # WS 只推一个轻量级完成信号 + 前 800 字预览；前端再 GET /api/tasks/{id}
        # 拿到 writing_output / final_response 完整内容（已存到 session_mgr）。
        # task_end 也走 _pub_event：落盘 JSONL 后刷新页面回放才能看到
        # 「任务已完成」终态（旧实现只进 Redis，回放侧 task_end 永远缺失）。
        _pub_event(
            task_id,
            "task_end",
            "format_response",
            {
                "status": "completed",
                "final_response_preview": (result.get("final_response", "") or "")[:800],
                "final_response_length": len(result.get("final_response", "") or ""),
                "writing_output_length": len(result.get("writing_output", "") or ""),
            },
        )

    except TaskCancelledError:
        # 用户主动取消：标记任务为 cancelled（cancel 会置 status 并发出取消信号）
        logger.info("任务已被取消: %s", task_id)
        get_session_manager().cancel(task_id)
        # 取消同样落盘 task_end（带 status=cancelled），回放侧终态正确
        _pub_event(
            task_id,
            "task_end",
            "orchestrator",
            {"status": "cancelled", "message": "任务已被用户取消"},
        )
    except Exception as e:
        import traceback

        logger.error("Orchestrator failed for task %s:\n%s", task_id, traceback.format_exc())
        session_mgr = get_session_manager()
        session_mgr.update(
            task_id,
            status="error",
            final_response=f"错误: {str(e)}",
            messages=[
                {
                    "id": "error",
                    "msg_type": "system",
                    "content": f"主智能体运行失败: {str(e)}",
                }
            ],
        )
        _pub_event(
            task_id,
            "task_end",
            "orchestrator",
            {"status": "error", "message": str(e)},
        )
    finally:
        # 清理取消事件
        get_session_manager().cleanup_cancel_event(task_id)


# ── Document export ────────────────────────────────────────────────

import io

from fastapi import Query
from fastapi.responses import Response, StreamingResponse


@tasks_router.get("/tasks/{task_id}/export")
async def export_document(
    task_id: str,
    format: str = Query("md", description="导出格式: md | latex | docx | xlsx | csv"),
    user: GitHubUser | None = Depends(get_current_user),
):
    """导出方案模式生成的结果文档。

    - format=md:    Markdown 原文
    - format=latex: LaTeX .tex 文件
    - format=docx:  Word .docx 文件
    - format=xlsx:  Excel 结果表
    - format=csv:   CSV 数据文件
    """
    task = _owned_task_or_404(task_id, resolve_user_id(user))

    final_response = task.get("final_response", "")
    if not final_response:
        raise HTTPException(status_code=400, detail="任务尚未完成或未生成文档")

    # 尝试从 final_response 提取各部分
    writing = task.get("writing_output") or ""
    task.get("model_output") or ""

    if format == "latex":
        return _export_latex(final_response, writing)

    elif format == "docx":
        return _export_docx(final_response, title=task.get("problem", "数学建模方案")[:80])

    elif format == "xlsx":
        return _export_xlsx(task_id)

    elif format == "csv":
        return _export_csv(task_id)

    else:  # md
        return Response(
            content=final_response.encode("utf-8"),
            media_type="text/markdown; charset=utf-8",
            headers={
                "Content-Disposition": f"attachment; filename=modeling_solution_{task_id}.md",
            },
        )


def _export_latex(full_text: str, writing_output: str) -> Response:
    """从输出中提取/生成 LaTeX 并返回 .tex 下载。

    修复历史缺陷：旧实现的代码块正则把语言标记写成可选（```(?:latex|tex)?），
    于是会匹配**任意**首个代码块——实测导出的 .tex 实际是 Python 代码。
    现在的顺序：显式 ```latex/tex 代码块 → 已是完整文档则原样 → 由 markdown
    生成可编译的 ctexart 文档（标题映射章节、表格转 tabular、公式原样保留）。
    """
    from app.services.md_docx import (
        content_disposition,
        extract_explicit_latex,
        markdown_to_latex,
    )

    text = writing_output or full_text
    latex = extract_explicit_latex(text)
    if not latex:
        if text.lstrip().startswith("\\documentclass"):
            latex = text
        else:
            latex = markdown_to_latex(text)

    return Response(
        content=latex.encode("utf-8"),
        media_type="application/x-latex; charset=utf-8",
        headers={
            "Content-Disposition": content_disposition(
                "modeling_paper.tex", fallback="modeling_paper.tex"
            )
        },
    )


def _resolve_image_path(url: str) -> Path | None:
    """把 /api/task_files/... 或 /api/images/... URL 解析为本地文件路径。

    真源在 `app.core.node_helpers.resolve_task_media_path`：写作定稿时的
    「图片引用是否真实存在」校验与这里的 DOCX 插图必须共用同一套解析，
    否则会出现「校验说图在、导出插不上」这类静默不一致。
    """
    from app.core.node_helpers import resolve_task_media_path

    return resolve_task_media_path(url)


def _export_docx(content: str, title: str = "数学建模方案") -> StreamingResponse:
    """将 Markdown 转换为 Word .docx 并返回（支持插入图表）。

    解析走 `app/services/md_docx.py` 的共享实现（单一真源）。旧版本自己写了一套
    「简单转换」：**跳过表格**、不解析行内标记，导致同一篇论文走
    `/api/export/docx` 与 `/api/tasks/{id}/export?format=docx` 的结果不一致。
    """
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt

    from app.services.md_docx import content_disposition, markdown_to_docx

    doc = Document()

    # 设置默认字体
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Times New Roman"
    font.size = Pt(12)

    # 标题
    heading = doc.add_heading(title, level=1)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # 共享解析器：标题/列表/表格/引用/代码块/行内格式 + 图片（本地路径由解析器注入）
    markdown_to_docx(doc, content, image_resolver=_resolve_image_path)

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)

    # 标题多为中文（题目文本），不能直接进 HTTP 头（latin-1），走 RFC 5987
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": content_disposition(
                f"{title}.docx", fallback="modeling_solution.docx"
            )
        },
    )


def _latest_task_file(task_dir: Path, pattern: str) -> Path | None:
    """任务文件区里最新的匹配文件（按 mtime，同 mtime 退化为文件名倒序）。

    为什么不能 `sorted(glob(...))[0]`：持久化文件名是「原名--内容hash.后缀」
    （见 node_helpers._persist_task_files），字典序与生成顺序无关。
    实测任务 222e0839 产出过两份结果表（`results--634f20b5.xlsx` 与
    `results--0d33e0a5.xlsx`），按字典序固定取到其中一份——用户点
    「Excel (.xlsx)」可能拿到上一轮的中间结果。按 mtime 取最新才对应
    论文引用的那一轮产物。
    """
    files = [p for p in task_dir.glob(pattern) if p.is_file()]
    if not files:
        return None
    return max(files, key=lambda p: (p.stat().st_mtime, p.name))


def _export_xlsx(task_id: str) -> Response:
    """导出任务生成的 xlsx 结果文件（多轮时取最新一轮）。"""
    from pathlib import Path as _Path

    settings = get_settings()
    task_dir = _Path(settings.project_root) / "data" / "task_files" / task_id

    xlsx_path = _latest_task_file(task_dir, "*.xlsx")
    if xlsx_path is None:
        raise HTTPException(status_code=404, detail="未找到 xlsx 结果文件")

    return FileResponse(
        str(xlsx_path),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=f"results_{task_id}.xlsx",
    )


def _export_csv(task_id: str) -> Response:
    """导出任务生成的 CSV 数据文件（多轮时取最新一轮）。"""
    from pathlib import Path as _Path

    settings = get_settings()
    task_dir = _Path(settings.project_root) / "data" / "task_files" / task_id

    csv_path = _latest_task_file(task_dir, "*.csv")
    if csv_path is None:
        raise HTTPException(status_code=404, detail="未找到 CSV 数据文件")

    return FileResponse(
        str(csv_path),
        media_type="text/csv; charset=utf-8",
        filename=f"data_{task_id}.csv",
    )


# ── Package download ──────────────────────────────────────────────


@tasks_router.get("/tasks/{task_id}/package")
async def download_package(
    task_id: str,
    user: GitHubUser | None = Depends(get_current_user),
):
    """下载完整结果包（zip：论文 + 数据 + 图表 + 代码）。"""
    _owned_task_or_404(task_id, resolve_user_id(user))
    from pathlib import Path as _Path

    settings = get_settings()
    task_dir = _Path(settings.project_root) / "data" / "task_files" / task_id

    # 尝试找已有 zip（多轮任务可能留下多个，取最新一份）
    zip_path = _latest_task_file(task_dir, "*.zip")
    if zip_path is not None:
        return FileResponse(
            str(zip_path),
            media_type="application/zip",
            filename=f"{task_id}_results.zip",
        )

    # 动态生成 zip
    try:
        from app.services.result_packager import ResultPackager

        packager = ResultPackager(task_id, settings.project_root)
        zip_path = packager.build_zip_package()
        if zip_path.exists():
            return FileResponse(
                str(zip_path),
                media_type="application/zip",
                filename=f"{task_id}_results.zip",
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"打包失败: {e}")

    raise HTTPException(status_code=404, detail="无结果文件可打包")
