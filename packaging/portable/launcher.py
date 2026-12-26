"""MathModelAgent 便携版一键启动器（免安装 Python / Node.js / pnpm）。

由同目录 Start.bat 调用：
1. 首次启动自动根据 backend/.env.example 生成安全的本机 backend/.env；
2. 检测端口（默认 8002）：若已有 MathModelAgent 在运行，直接打开浏览器；
   若被其他程序占用，自动顺延选择空闲端口；
3. 通过 FastAPI 单进程同时托管 API、WebSocket 与 web/ 预构建前端；
4. 等待 /api/health 就绪后自动在默认浏览器打开应用；
5. 关闭本窗口或按 Ctrl+C 即停止服务。
"""

from __future__ import annotations

import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "backend"
WEB_DIR = ROOT / "web"
DEFAULT_PORT = 8002
HOST = "127.0.0.1"


def _pause(msg: str = "\n按回车键退出...") -> None:
    try:
        input(msg)
    except (EOFError, KeyboardInterrupt):
        pass


def _is_port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        try:
            s.connect((HOST, port))
            return True
        except OSError:
            return False


def _is_our_server(port: int) -> bool:
    try:
        with urllib.request.urlopen(
            f"http://{HOST}:{port}/api/health", timeout=1.5
        ) as resp:
            return resp.status == 200
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def _pick_port(preferred: int = DEFAULT_PORT, max_tries: int = 20) -> tuple[int, bool]:
    """返回 (port, already_running)。"""
    for port in range(preferred, preferred + max_tries):
        if not _is_port_open(port):
            return port, False
        if _is_our_server(port):
            return port, True
    raise RuntimeError(f"端口 {preferred}–{preferred + max_tries - 1} 均被其他程序占用")


def _replace_env_line(text: str, key: str, value: str) -> str:
    pattern = re.compile(rf"^{re.escape(key)}=.*$", re.MULTILINE)
    line = f"{key}={value}"
    if pattern.search(text):
        return pattern.sub(line, text, count=1)
    return text.rstrip() + f"\n{line}\n"


def _ensure_env_file(port: int) -> None:
    """首次启动时生成本机默认 backend/.env（仅本机监听 + 随机 JWT_SECRET）。"""
    env_file = BACKEND_DIR / ".env"
    if env_file.exists():
        return
    example = BACKEND_DIR / ".env.example"
    if not example.exists():
        raise FileNotFoundError("缺少 backend/.env.example，请确认已完整解压压缩包")

    text = example.read_text(encoding="utf-8")
    text = _replace_env_line(text, "JWT_SECRET", secrets.token_hex(32))
    text = _replace_env_line(text, "HOST", HOST)
    text = _replace_env_line(text, "PORT", str(port))
    text = _replace_env_line(text, "DEBUG", "false")
    text = _replace_env_line(text, "SANDBOX_BACKEND", "subprocess")
    # 清空示例占位符，避免误判为已配置真实 Key
    for key in (
        "DEEPSEEK_API_KEY",
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "GITHUB_CLIENT_ID",
        "GITHUB_CLIENT_SECRET",
    ):
        text = _replace_env_line(text, key, "")
    text = _replace_env_line(
        text, "GITHUB_REDIRECT_URI", f"http://{HOST}:{port}/auth/callback"
    )
    env_file.write_text(text, encoding="utf-8")
    print("[初始化] 已生成本机配置文件 backend\\.env（仅本机 127.0.0.1 可访问）", flush=True)


def _open_browser_when_ready(port: int, stop_event: threading.Event) -> None:
    url = f"http://{HOST}:{port}"
    deadline = time.monotonic() + 90.0
    while not stop_event.is_set() and time.monotonic() < deadline:
        if _is_our_server(port):
            print(f"\n[就绪] 正在浏览器打开 {url} ...", flush=True)
            webbrowser.open(url)
            return
        stop_event.wait(0.8)
    if not stop_event.is_set():
        print(f"\n[提示] 服务启动较慢，可稍后手动访问 {url}", flush=True)


def main() -> int:
    print("=" * 54)
    print("  MathModelAgent 便携版 — 数学建模多智能体平台")
    print("=" * 54)
    print()

    if not (BACKEND_DIR / "app" / "main.py").is_file():
        print("[错误] 缺少 backend\\app\\main.py，请确认已完整解压压缩包。")
        _pause()
        return 1
    if not (WEB_DIR / "index.html").is_file():
        print("[错误] 缺少 web\\index.html，请确认已完整解压压缩包。")
        _pause()
        return 1

    try:
        port, already_running = _pick_port(DEFAULT_PORT)
    except RuntimeError as exc:
        print(f"[错误] {exc}")
        _pause()
        return 1

    url = f"http://{HOST}:{port}"
    if already_running:
        print(f"[提示] 检测到服务已在 {url} 运行，正在为你打开浏览器...")
        webbrowser.open(url)
        return 0

    try:
        _ensure_env_file(port)
    except Exception as exc:
        print(f"[错误] 初始化配置失败：{exc}")
        _pause()
        return 1

    env = os.environ.copy()
    env["FRONTEND_DIST_DIR"] = str(WEB_DIR)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    print(f"[启动] 服务地址：{url}")
    print("[提示] 首次启动请稍候几秒；保持本窗口打开，关闭窗口或按 Ctrl+C 停止服务。")
    print()

    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        HOST,
        "--port",
        str(port),
        "--workers",
        "1",
        "--limit-concurrency",
        "64",
        "--timeout-keep-alive",
        "30",
    ]

    stop_event = threading.Event()
    opener = threading.Thread(
        target=_open_browser_when_ready, args=(port, stop_event), daemon=True
    )
    opener.start()

    proc = subprocess.Popen(cmd, cwd=str(BACKEND_DIR), env=env)
    try:
        return_code = proc.wait()
    except KeyboardInterrupt:
        print("\n[停止] 正在关闭服务...")
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
        return_code = 0
    finally:
        stop_event.set()

    if return_code != 0:
        print(f"\n[错误] 服务异常退出（退出码 {return_code}），请查看上方日志。")
        _pause()
    return return_code


if __name__ == "__main__":
    raise SystemExit(main())
