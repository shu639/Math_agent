# -*- coding: utf-8 -*-
"""Verify deck facts against the Math_agent source tree before building.

Run with the system Python (PyYAML is available).  Exits non-zero on any
mismatch so the build cannot silently ship stale numbers.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")

import content as C  # noqa: E402

EXPECTED_NAMES = {
    "optimization-modeling",
    "prediction-modeling",
    "evaluation-modeling",
    "sensitivity-analysis",
    "paper-structure",
    "chart-standards",
    "chart-templates",
}

EXPECTED_PLAN_SKILLS = [
    "chart-standards",
    "chart-templates",
    "paper-structure",
    "sensitivity-analysis",
    "optimization-modeling",
]

EXPECTED_BODIES = {
    "chart-standards": 1902,
    "chart-templates": 3593,
    "optimization-modeling": 920,
    "paper-structure": 878,
    "prediction-modeling": 750,
    "evaluation-modeling": 735,
    "sensitivity-analysis": 711,
}

EXPECTED_ROLE_LOADS = {
    "analysis": 0,
    "modeling": 1041,
    "data_preprocessing": 5766,
    "solving": 5766,
    "verification": 833,
    "writing": 986,
}

FORBIDDEN = [
    "完全一致", "复刻", "同款", "两位成员", "47 张", "89 张",
    "147 个", "864ab2e3", "9ad383ce", "github.com",
]


def fail(msg: str, errors: list[str]) -> None:
    errors.append(msg)


def walk_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from walk_strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from walk_strings(v)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--repo",
        default=str(Path(__file__).resolve().parents[3]),
        help="Math_agent repository root (defaults to this file's repo root)",
    )
    parser.add_argument(
        "--events",
        default="",
        help="task event JSONL; defaults to backend/data/task_events/e2e_test.jsonl, "
             "then content/plan_event.jsonl",
    )
    parser.add_argument(
        "--q3",
        default=r"D:\zhuomian\智能体\答辩准备\q3_data.py",
        help="optional defense-material source for the team-division quote check",
    )
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    backend = repo / "backend"
    if not backend.exists():
        print(f"ERROR: backend not found: {backend}")
        return 1

    sys.path.insert(0, str(backend))
    try:
        from app.skills import loader  # type: ignore
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: cannot import app.skills.loader: {exc}")
        return 1

    errors: list[str] = []

    # 1. Skill catalog
    skills = loader.list_skills()
    names = {s.name for s in skills}
    if names != EXPECTED_NAMES:
        fail(f"skill names mismatch: {sorted(names)} != {sorted(EXPECTED_NAMES)}", errors)
    if len(skills) != 7:
        fail(f"expected 7 skills, got {len(skills)}", errors)

    # 2. Content table matches loader fields
    content_names = {row[1] for row in C.SKILLS}
    if content_names != names:
        fail(f"content SKILLS names mismatch: {sorted(content_names)}", errors)
    for row in C.SKILLS:
        name, types, agents, priority = row[1], row[2], row[3], row[4]
        s = next((x for x in skills if x.name == name), None)
        if s is None:
            continue
        expected_types = "不限题型" if not s.problem_types else " / ".join(s.problem_types)
        expected_agents = " / ".join(s.agents)
        if types != expected_types:
            fail(f"{name}: types {types!r} != {expected_types!r}", errors)
        if agents != expected_agents:
            fail(f"{name}: agents {agents!r} != {expected_agents!r}", errors)
        if str(s.priority) != priority:
            fail(f"{name}: priority {priority!r} != {s.priority}", errors)

    # 3. Optimization hits
    hits = [s.name for s in loader.resolve_skills("optimization", None)]
    if hits != EXPECTED_PLAN_SKILLS:
        fail(f"optimization hits {hits!r} != {EXPECTED_PLAN_SKILLS!r}", errors)

    # 4. Individual skill body lengths and per-role rendered section lengths
    for name, expected in EXPECTED_BODIES.items():
        skill = loader.load_skill(name)
        if skill is None or len(skill.body) != expected:
            got = len(skill.body) if skill else None
            fail(f"{name}: body {got} != {expected}", errors)
    for row in C.SKILL_BODIES:
        if row[0] not in EXPECTED_BODIES or row[1] != EXPECTED_BODIES[row[0]]:
            fail(f"content SKILL_BODIES mismatch: {row}", errors)
    for role, expected in EXPECTED_ROLE_LOADS.items():
        section = loader.render_skills_section(
            loader.resolve_skills("optimization", role)
        )
        if len(section) != expected:
            fail(f"{role}: section {len(section)} != {expected}", errors)
    for row in C.ROLE_LOADS:
        if row[0] not in EXPECTED_ROLE_LOADS or row[1] != EXPECTED_ROLE_LOADS[row[0]]:
            fail(f"content ROLE_LOADS mismatch: {row}", errors)

    # 5. Real plan event (fall back to the checked-in fixture for a clone)
    if args.events:
        event_path = Path(args.events)
    else:
        event_path = backend / "data" / "task_events" / "e2e_test.jsonl"
        if not event_path.exists():
            event_path = Path(__file__).resolve().parent.parent / "content" / "plan_event.jsonl"
    if not event_path.exists():
        fail(f"plan event missing: {event_path}", errors)
    else:
        found = None
        with event_path.open(encoding="utf-8") as fh:
            for line in fh:
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if obj.get("event") == "plan" and "skills" in obj.get("data", {}):
                    found = obj
                    break
        if found is None:
            fail("no plan event with skills in e2e_test.jsonl", errors)
        elif found["data"]["skills"] != EXPECTED_PLAN_SKILLS:
            fail(f"plan event skills mismatch: {found['data']['skills']}", errors)
        elif found.get("seq") != 6:
            fail(f"plan event seq {found.get('seq')} != 6", errors)

    # 6. Team division quote exists in the source (optional outside this workspace)
    q3 = Path(args.q3)
    if not q3.exists():
        print(f"WARN: team source not found, skipping quote check: {q3}")
    else:
        text = q3.read_text(encoding="utf-8")
        for phrase in ("主后端的多智能体流水线", "主前端与学习中心的数据链路",
                       "作品说明书、演示视频和答辩材料", "知识库内容两边各写一半"):
            if phrase not in text:
                fail(f"team quote missing: {phrase}", errors)

    # 7. Forbidden claims in content (allow the documented doc-drift example)
    for name, value in vars(C).items():
        if name.startswith("__") or name == "FAIL_ROWS":
            continue
        for s in walk_strings(value):
            for bad in FORBIDDEN:
                if bad in s:
                    fail(f"forbidden text {bad!r} in: {s[:80]!r}", errors)

    # 8. Screenshot asset
    shot = Path(__file__).resolve().parent.parent / "assets" / "solution-timeline-2026-08.png"
    if not shot.exists():
        fail(f"screenshot asset missing: {shot}", errors)
    else:
        try:
            from PIL import Image
            w, h = Image.open(shot).size
            if (w, h) != (1728, 972):
                fail(f"screenshot size {w}x{h} != 1728x972", errors)
        except Exception as exc:  # noqa: BLE001
            fail(f"cannot open screenshot: {exc}", errors)

    if errors:
        print(f"FACT CHECK FAILED ({len(errors)} issues)")
        for e in errors:
            print("  -", e)
        return 1

    print("FACT CHECK OK")
    print(f"  skills: {len(skills)} -> {', '.join(sorted(names))}")
    print(f"  optimization hits: {', '.join(hits)}")
    print(f"  body chars: {EXPECTED_BODIES}")
    print(f"  role section chars: {EXPECTED_ROLE_LOADS}")
    print(f"  plan event: {event_path.name} seq 6, 5 skills")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
