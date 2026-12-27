"""Windows 桌面入口。启动本地服务，浏览器就绪后保留一个可关闭的小窗口。"""

import ctypes
import gc
import json
import os
import socket
import sys
import threading
import time
import traceback
import webbrowser
from http.client import HTTPConnection, HTTPException
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
EVENT = r"Local\MathModelAgent-Paper.Desktop"
LOG = ROOT / "desktop.log"


def first_instance():
    """同一会话再次双击时，通知原窗口打开浏览器。安装器也会检查此事件。"""
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateEventW.restype = wintypes.HANDLE
    kernel.CreateEventW.argtypes = [
        ctypes.c_void_p,
        wintypes.BOOL,
        wintypes.BOOL,
        wintypes.LPCWSTR,
    ]
    kernel.SetEvent.argtypes = [wintypes.HANDLE]
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    handle = kernel.CreateEventW(None, False, False, EVENT)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        kernel.SetEvent(handle)
        return None
    # 句柄由进程持有，退出时由 Windows 关闭。
    return lambda: kernel.WaitForSingleObject(handle, 0) == 0


def bind_local(port: int) -> socket.socket:
    """预先绑定套接字，避免端口探测与实际监听之间被其他进程抢占。"""
    sock = socket.socket()
    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    try:
        sock.bind((HOST, port))
    except OSError:
        sock.bind((HOST, 0))
    return sock


def ready(port: int) -> bool:
    # 直连回环，不经过系统代理，也不跟随重定向。
    conn = HTTPConnection(HOST, port, timeout=1)
    try:
        conn.request("GET", "/api/health")
        response = conn.getresponse()
        if response.status != 200:
            return False
        data = json.loads(response.read())
        if data.get("status") != "ok" or data.get("service") != "math-model-agent":
            return False
        conn.request("GET", "/")
        page = conn.getresponse()
        return page.status == 200 and b'id="app"' in page.read()
    except (OSError, HTTPException, ValueError):
        return False
    finally:
        conn.close()


class Service(threading.Thread):
    def __init__(self, sock):
        super().__init__(daemon=True)
        self.sock = sock
        self.port = sock.getsockname()[1]
        self.url = f"http://{HOST}:{self.port}/"
        self.server = None
        self.cancelled = threading.Event()

    def stop(self):
        self.cancelled.set()
        if self.server is not None:
            self.server.should_exit = True

    def run(self):
        try:
            import uvicorn
            from launcher import _ensure_env_file

            os.chdir(ROOT / "backend")
            if not (ROOT / "web/index.html").is_file():
                raise FileNotFoundError("缺少 web/index.html，请重新安装")
            _ensure_env_file(self.port)
            os.environ.update(
                FRONTEND_DIST_DIR=str(ROOT / "web"),
                HOST=HOST,
                PORT=str(self.port),
                GITHUB_REDIRECT_URI=self.url + "auth/callback",
            )
            from local_app import app

            config = uvicorn.Config(
                app,
                host=HOST,
                port=self.port,
                proxy_headers=False,
                access_log=False,
                timeout_graceful_shutdown=8,
                timeout_keep_alive=30,
            )
            self.server = uvicorn.Server(config)
            if not self.cancelled.is_set():
                self.server.run(sockets=[self.sock])
        except (Exception, SystemExit):
            traceback.print_exc()
        finally:
            self.sock.close()


def run_window(reopen):
    import tkinter as tk
    from tkinter import messagebox, ttk

    from launcher import DEFAULT_PORT

    root = tk.Tk()
    root.title("MathModelAgent-Paper")
    root.iconbitmap(str(ROOT / "app.ico"))
    root.resizable(False, False)
    panel = ttk.Frame(root, padding=22)
    panel.pack(fill="both")
    ttk.Label(
        panel, text="数学建模智能体", font=("Microsoft YaHei UI", 14, "bold")
    ).pack(anchor="w")
    status = tk.StringVar(value="本地服务启动中，稍后会自动打开浏览器…")
    ttk.Label(panel, textvariable=status, padding=(0, 12)).pack(anchor="w")
    ttk.Label(panel, text="使用期间请保留此窗口，关闭窗口会停止服务。").pack(anchor="w")
    buttons = ttk.Frame(panel, padding=(0, 18, 0, 0))
    buttons.pack(fill="x")

    service = Service(bind_local(DEFAULT_PORT))
    opened = False
    stopping = False
    deadline = time.monotonic() + 180

    def open_browser():
        if not webbrowser.open(service.url):
            root.deiconify()
            messagebox.showinfo("打开浏览器", f"请在浏览器地址栏中输入 {service.url}")
        else:
            root.iconify()

    def close():
        nonlocal stopping
        if (
            not stopping
            and opened
            and not messagebox.askokcancel(
                "退出 MathModelAgent-Paper",
                "正在运行的任务可能中断。确定停止本机服务并退出吗？",
            )
        ):
            return
        stopping = True
        status.set("正在停止本地服务…")
        launch.config(state="disabled")
        service.stop()

    def tick():
        nonlocal opened
        if not service.is_alive():
            if not stopping:
                root.deiconify()
                messagebox.showerror(
                    "服务未能正常运行",
                    f"请查看启动日志，注意保护其中的个人信息。\n{LOG}",
                )
            root.destroy()
            return
        if not opened and not stopping and time.monotonic() >= deadline:
            messagebox.showerror("启动超时", f"请检查启动日志。\n{LOG}")
            close()
        if not stopping:
            again = reopen()
            if (
                not opened
                and service.server
                and service.server.started
                and ready(service.port)
            ):
                opened = True
                status.set("运行中  " + service.url)
                launch.config(state="normal")
                open_browser()
            elif opened and again:
                open_browser()
        root.after(400, tick)

    launch = ttk.Button(
        buttons, text="打开浏览器", state="disabled", command=open_browser
    )
    launch.pack(side="left")
    ttk.Button(buttons, text="停止并退出", command=close).pack(side="right")
    root.protocol("WM_DELETE_WINDOW", close)
    service.start()
    root.after(250, tick)
    root.mainloop()


def main():
    reopen = first_instance()
    if reopen is None:
        return
    # pythonw 没有标准输出。先设置日志，再导入便携版启动器和 Uvicorn。
    sys.stdout = sys.stderr = LOG.open("w", encoding="utf-8", buffering=1)
    sys.path[:0] = [str(ROOT), str(ROOT / "backend")]
    run_window(reopen)
    # Tk 对象必须在主线程回收，不能留到后端线程的下一次垃圾回收。
    gc.collect()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        ctypes.windll.user32.MessageBoxW(
            None, f"启动失败，请检查安装目录及日志。\n{LOG}", "MathModelAgent-Paper", 16
        )
        sys.exit(1)
