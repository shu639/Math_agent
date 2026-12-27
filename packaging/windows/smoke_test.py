"""用安装后的 python.exe 在干净的 Windows 测试机上验证桌面启动流程。"""

import json
import socket
import subprocess
import sys
import httpx
import tkinter as tk
import webbrowser
from contextlib import redirect_stderr, redirect_stdout
from http.client import HTTPConnection
from pathlib import Path
from tkinter import messagebox
from unittest.mock import patch
from urllib.parse import urlsplit


def main():
    root = Path(sys.executable).parent.parent
    assert (root / "desktop.py").is_file(), "请使用安装目录下的 python.exe"
    sys.path.insert(0, str(root))
    import desktop

    assert (root / "backend/.env").exists() == ("--restart" in sys.argv), "只在全新安装、无个人数据的测试机运行"
    calls = []
    errors = []
    window = tk.Tk()
    window.after(180_000, window.destroy)

    def opened(url):
        calls.append(url)
        if len(calls) == 1:
            port = urlsplit(url).port
            conn = HTTPConnection("127.0.0.1", port, timeout=30)
            conn.request("GET", "/api/knowledge/methods")
            methods = json.loads(conn.getresponse().read())
            conn.close()
            assert isinstance(methods, list) and methods[0]["name"]
            with httpx.Client(base_url=url, trust_env=False, timeout=30) as client:
                assert client.get("/api/health").json()["status"] == "ok"
                for path in ("/", "/solution", "/knowledge", "/apikeys"):
                    assert 'id="app"' in client.get(path).raise_for_status().text
                data = b"x,y\n1,3\n2,5\n3,7\n"
                result = client.post("/api/files/upload", files={"file": ("linear.csv", data)})
                assert client.get(result.raise_for_status().json()["url"]).content == data
            # 另一个 pythonw 启动器应通知现有实例并立即退出。
            subprocess.run(
                [root / "python/pythonw.exe", "-I", "-X", "utf8", root / "desktop.py"],
                check=True,
                timeout=20,
            )
        else:
            window.after(300, stop)
        return True

    def stop():
        handler = window.protocol("WM_DELETE_WINDOW")
        window.tk.call(handler)

    with (
        socket.socket() as busy,
        patch.object(tk, "Tk", return_value=window),
        patch.object(messagebox, "askokcancel", return_value=True),
        patch.object(
            messagebox, "showerror", side_effect=lambda *args: errors.append(args)
        ),
        patch.object(webbrowser, "open", side_effect=opened),
        redirect_stdout(sys.stdout),
        redirect_stderr(sys.stderr),
    ):
        busy.bind(("127.0.0.1", 8002))
        busy.listen()
        desktop.main()

    assert not errors and len(calls) == 2 and calls[0] == calls[1], (errors, calls)
    url = urlsplit(calls[0])
    assert url.hostname == "127.0.0.1" and url.port != 8002
    assert (root / "backend/.env").exists()
    with socket.socket() as probe:
        assert probe.connect_ex((url.hostname, url.port)) != 0, "服务还在运行"
    print("PASS  本机启动、端口冲突、二次打开、停止服务")


if __name__ == "__main__":
    main()
