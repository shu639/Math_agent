"""将上游便携版的页面、服务和初始化逻辑打成独立 Windows x64 安装包。"""

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parents[1]
OUT = ROOT / "dist-portable"
PROJECT = ROOT / "backend/pyproject.toml"
VERSION = tomllib.loads(PROJECT.read_text(encoding="utf-8"))["project"]["version"]


def stage_runtime(stage: Path):
    # uv 校验并解压 Windows 运行时。安装器使用完整发行版中的 Tcl/Tk 和 pythonw。
    with tempfile.TemporaryDirectory() as temp:
        subprocess.run(
            [
                "uv",
                "python",
                "install",
                "--no-bin",
                "--no-registry",
                "--install-dir",
                temp,
                "cpython-3.12-windows-x86_64-none",
            ],
            check=True,
        )
        (interpreter,) = Path(temp).glob("cpython-*-windows-x86_64-none")
        runtime = stage / "python"
        shutil.copytree(
            interpreter,
            runtime,
            ignore=shutil.ignore_patterns(
                "python", "__pycache__", "*.pyc", "Scripts", "include", "libs"
            ),
        )
    packages = runtime / "Lib/site-packages"
    subprocess.run(
        [
            "uv",
            "pip",
            "install",
            "--target",
            str(packages),
            "--only-binary",
            ":all:",
            "--python-platform",
            "x86_64-pc-windows-msvc",
            "--python-version",
            "3.12",
            "-r",
            str(PROJECT),
            "--extra",
            "ocr",
            "--extra",
            "search",
            "--extra",
            "export",
            "msvc-runtime==14.51.36231",
        ],
        check=True,
    )
    # 新装 Windows 不一定有科学计算库需要的 VC++ 运行库。
    for dll in (packages / "Scripts").glob("*.dll"):
        shutil.copy2(dll, runtime)
    for file in ("pythonw.exe", "msvcp140.dll", "DLLs/_tkinter.pyd"):
        if not (runtime / file).is_file():
            raise FileNotFoundError(file)
    # 交叉安装时产生的命令行脚本可能带有构建机路径，桌面版不使用它们。
    for folder in ("bin", "Scripts"):
        if (packages / folder).is_dir():
            shutil.rmtree(packages / folder)


def stage_app(stage: Path):
    # 仅复制受版本控制的源码和初始知识库，避免把个人导入、会话、密钥带入安装包。
    paths = subprocess.check_output(
        [
            "git",
            "ls-files",
            "-z",
            "--",
            "backend/app",
            "backend/knowledge_base",
            "backend/.env.example",
            "backend/sandbox_wrapper.py",
        ],
        cwd=ROOT,
    ).decode("utf-8")
    for rel in paths.rstrip("\0").split("\0"):
        dst = stage / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dst)
    shutil.copy2(SRC.parent / "portable/launcher.py", stage)
    for name in ("desktop.py", "local_app.py", "app.ico"):
        shutil.copy2(SRC / name, stage)
    dist = ROOT / "frontend/dist"
    web = stage / "web"
    shutil.copytree(dist / "assets", web / "assets")
    shutil.copy2(SRC / "icon.png", web)
    # 仅移除安装版首页的外部字体请求，离线时直接使用系统字体。
    html = (dist / "index.html").read_text(encoding="utf-8")
    html = re.sub(
        r'<link\b[^>]*href="https://fonts\.(?:googleapis|gstatic)\.com[^>]*>', "", html
    )
    (web / "index.html").write_text(html, encoding="utf-8")


def build():
    output = OUT / f"MathModelAgent-Setup-{VERSION}-x64.exe"
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp)
        stage_runtime(stage)
        stage_app(stage)
        flag = "/" if os.name == "nt" else "-"
        subprocess.run(
            [
                "makensis",
                f"{flag}V2",
                f"{flag}DVERSION={VERSION}",
                f"{flag}DSTAGE={stage}",
                f"{flag}DOUTPUT={output}",
                "setup.nsi",
            ],
            cwd=SRC,
            check=True,
        )
    with output.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    output.with_suffix(".exe.sha256").write_text(
        f"{digest}  {output.name}\n", encoding="utf-8"
    )
    print(output, digest)


if __name__ == "__main__":
    build()
