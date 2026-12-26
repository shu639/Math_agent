"""构建 MathModelAgent Windows x64 绿色便携包（含嵌入式 Python + 依赖 + 预构建前端）。

典型用法（在 Windows 上运行，推荐由 GitHub Actions windows-latest 调用）::

    # 需先构建前端: cd frontend && pnpm install --frozen-lockfile && pnpm build
    python packaging/portable/build_portable.py --version v0.1.0

产物::

    dist-portable/MathModelAgent-windows-x64-<version>.zip
    dist-portable/MathModelAgent-windows-x64-<version>.zip.sha256

特点：
- 不打包任何本地 .env / backend/data / tests / __pycache__，杜绝隐私与密钥泄漏；
- 从 backend/pyproject.toml 动态读取 dependencies + optional-dependencies，单一真源；
- 直接用嵌入式 Python 安装 wheel 到 python/Lib/site-packages，避免 editable 路径失效；
- 打包前做一次冒烟测试（导入 app.main 与核心科学计算库）。
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import tomllib
import urllib.request
import zipfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
PORTABLE_SRC = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIST = ROOT / "frontend" / "dist"
DEFAULT_OUT_DIR = ROOT / "dist-portable"

PYTHON_VERSION = "3.11.9"
PYTHON_EMBED_URL = (
    f"https://www.python.org/ftp/python/{PYTHON_VERSION}/"
    f"python-{PYTHON_VERSION}-embed-amd64.zip"
)
GET_PIP_URL = "https://bootstrap.pypa.io/get-pip.py"
DEFAULT_EXTRAS = ("ocr", "search", "export")


def log(msg: str) -> None:
    print(msg, flush=True)


def _download(url: str, dest: Path) -> None:
    log(f"[下载] {url}")
    urllib.request.urlretrieve(url, dest)


def _read_requirements(pyproject_path: Path, extras: tuple[str, ...]) -> list[str]:
    data = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
    project = data["project"]
    reqs = list(project.get("dependencies", []))
    opt = project.get("optional-dependencies", {})
    for name in extras:
        reqs.extend(opt.get(name, []))
    # 去重但保留顺序
    seen: set[str] = set()
    unique: list[str] = []
    for r in reqs:
        if r not in seen:
            seen.add(r)
            unique.append(r)
    return unique


def _ignore_backend_junk(_directory: str, names: list[str]) -> set[str]:
    ignored: set[str] = set()
    for n in names:
        if n in ("__pycache__", ".pytest_cache", ".ruff_cache", ".env", "data", "tests"):
            ignored.add(n)
        elif n.endswith((".pyc", ".pyo", ".sqlite3")):
            ignored.add(n)
    return ignored


def _setup_embedded_python(python_dir: Path, cache_dir: Path) -> Path:
    embed_zip = cache_dir / f"python-{PYTHON_VERSION}-embed-amd64.zip"
    if not embed_zip.exists():
        _download(PYTHON_EMBED_URL, embed_zip)

    log(f"[解压] 嵌入式 Python {PYTHON_VERSION} -> {python_dir}")
    python_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(embed_zip, "r") as zf:
        zf.extractall(python_dir)

    # 启用 site-packages 并把 ..\backend 加入模块搜索路径
    # （存在 ._pth 文件时 Python 会忽略 PYTHONPATH，必须显式写入）
    pth_files = list(python_dir.glob("python*._pth"))
    if not pth_files:
        raise RuntimeError("未在嵌入式 Python 目录中找到 python*._pth")
    pth_file = pth_files[0]
    zip_name = pth_file.stem + ".zip"
    pth_file.write_text(
        f"{zip_name}\n.\nLib\\site-packages\n..\\backend\nimport site\n",
        encoding="utf-8",
    )

    get_pip = cache_dir / "get-pip.py"
    if not get_pip.exists():
        _download(GET_PIP_URL, get_pip)

    py_exe = python_dir / "python.exe"
    log("[安装] 引导 pip...")
    subprocess.run(
        [str(py_exe), str(get_pip), "--no-warn-script-location"],
        check=True,
    )
    return py_exe


def _install_dependencies(py_exe: Path, reqs: list[str], stage_dir: Path) -> None:
    req_file = stage_dir / "_portable_requirements.txt"
    req_file.write_text("\n".join(reqs) + "\n", encoding="utf-8")
    log(f"[安装] 安装 {len(reqs)} 条后端依赖到便携版 Python...")
    try:
        subprocess.run(
            [
                str(py_exe),
                "-m",
                "pip",
                "install",
                "--no-cache-dir",
                "--no-warn-script-location",
                "--prefer-binary",
                "-r",
                str(req_file),
            ],
            check=True,
        )
    finally:
        req_file.unlink(missing_ok=True)


def _prune_site_packages(python_dir: Path) -> None:
    """清理测试缓存与字节码，适当瘦身但不删运行时必需文件。"""
    site_packages = python_dir / "Lib" / "site-packages"
    if not site_packages.is_dir():
        return
    for p in list(site_packages.rglob("__pycache__")):
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
    # 清理 pip 自身之外的 wheel 安装临时残余
    for pattern in ("*.dist-info/direct_url.json",):
        for p in site_packages.glob(pattern):
            p.unlink(missing_ok=True)


def _copy_app_files(stage_dir: Path) -> None:
    log("[复制] 前端静态产物 -> web/")
    shutil.copytree(FRONTEND_DIST, stage_dir / "web")

    log("[复制] 后端代码与知识库 -> backend/（排除 .env / data / tests）")
    dst_backend = stage_dir / "backend"
    dst_backend.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        BACKEND_DIR / "app",
        dst_backend / "app",
        ignore=_ignore_backend_junk,
    )
    shutil.copytree(
        BACKEND_DIR / "knowledge_base",
        dst_backend / "knowledge_base",
        ignore=_ignore_backend_junk,
    )
    for rel in ("sandbox_wrapper.py", ".env.example", "pyproject.toml"):
        shutil.copy2(BACKEND_DIR / rel, dst_backend / rel)

    log("[复制] 启动脚本与说明")
    for fname in ("Start.bat", "launcher.py", "使用说明.txt"):
        shutil.copy2(PORTABLE_SRC / fname, stage_dir / fname)


def _smoke_test(py_exe: Path, stage_dir: Path) -> None:
    log("[验证] 便携包冒烟测试（导入核心依赖与 FastAPI app）...")
    code = (
        "import os, pathlib, sys;"
        "os.environ['FRONTEND_DIST_DIR'] = str(pathlib.Path.cwd().parent / 'web');"
        "os.environ['JWT_SECRET'] = 'smoke-test-secret';"
        "import numpy, scipy, pandas, matplotlib, networkx, pyarrow, sympy, cvxpy, "
        "docx, pdfplumber, chromadb, fastapi, uvicorn, langgraph, langchain_openai;"
        "from app.main import app;"
        "assert any(r.path == '/{full_path:path}' for r in app.routes), 'SPA route missing';"
        "print('SMOKE OK:', sys.version.split()[0], len(app.routes), 'routes')"
    )
    subprocess.run(
        [str(py_exe), "-c", code],
        cwd=str(stage_dir / "backend"),
        check=True,
    )


def _zip_directory(src_dir: Path, zip_path: Path) -> None:
    log(f"[压缩] 生成 {zip_path.name} ...")
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(
        zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as zf:
        for file in sorted(src_dir.rglob("*")):
            if file.is_file():
                arcname = Path("MathModelAgent") / file.relative_to(src_dir)
                zf.write(file, arcname.as_posix())


def _write_sha256(zip_path: Path) -> Path:
    h = hashlib.sha256()
    with open(zip_path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    sha_path = zip_path.with_suffix(zip_path.suffix + ".sha256")
    sha_path.write_text(f"{h.hexdigest()}  {zip_path.name}\n", encoding="utf-8")
    return sha_path


def main() -> int:
    parser = argparse.ArgumentParser(description="构建 MathModelAgent Windows 便携包")
    parser.add_argument("--version", default="dev", help="版本号或 tag，如 v0.1.0")
    parser.add_argument(
        "--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="输出目录"
    )
    parser.add_argument(
        "--extras",
        default=",".join(DEFAULT_EXTRAS),
        help="要包含的可选依赖分组，逗号分隔（默认 ocr,search,export）",
    )
    parser.add_argument(
        "--skip-smoke", action="store_true", help="跳过冒烟测试（不推荐）"
    )
    args = parser.parse_args()

    if sys.platform != "win32":
        log("[错误] Windows 嵌入式 Python 依赖须在 Windows 上构建。")
        return 1
    if not (FRONTEND_DIST / "index.html").is_file():
        log(f"[错误] 未找到前端构建产物 {FRONTEND_DIST / 'index.html'}")
        log("       请先运行：cd frontend && pnpm install --frozen-lockfile && pnpm build")
        return 1

    extras = tuple(e.strip() for e in args.extras.split(",") if e.strip())
    reqs = _read_requirements(BACKEND_DIR / "pyproject.toml", extras)

    out_dir: Path = args.out_dir.resolve()
    work_dir = out_dir / "_build_work"
    stage_dir = work_dir / "stage"
    cache_dir = work_dir / "cache"
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    stage_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)

    py_exe = _setup_embedded_python(stage_dir / "python", cache_dir)
    _install_dependencies(py_exe, reqs, stage_dir)
    _copy_app_files(stage_dir)
    _prune_site_packages(stage_dir / "python")

    if not args.skip_smoke:
        _smoke_test(py_exe, stage_dir)

    safe_ver = args.version.strip().replace("/", "-") or "dev"
    zip_name = f"MathModelAgent-windows-x64-{safe_ver}.zip"
    zip_path = out_dir / zip_name
    _zip_directory(stage_dir, zip_path)
    sha_path = _write_sha256(zip_path)

    size_mb = zip_path.stat().st_size / (1024 * 1024)
    log("")
    log(f"[完成] {zip_path} ({size_mb:.1f} MB)")
    log(f"[校验] {sha_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
