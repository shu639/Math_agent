"""桌面版 ASGI 入口。页面、API 和 WebSocket 均由现有便携版后端提供。"""

import mimetypes
import os
from pathlib import Path

from app.main import app as backend
from starlette.datastructures import Headers
from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Receive, Scope, Send
from starlette.websockets import WebSocketClose

# Windows 注册表可能把 .js 映射为 text/plain，导致浏览器拒绝加载 ES 模块。
mimetypes.add_type("text/javascript", ".js")


def _same_origin(scope: Scope) -> bool:
    # 以实际监听端口为准，不能仅靠 Host 判断网页是否同源。
    if not scope.get("server"):
        return False
    port = scope["server"][1]
    suffix = f":{port}" if port and port != 80 else ""
    headers = Headers(scope=scope)
    hosts = headers.getlist("host")
    allowed = (f"127.0.0.1{suffix}", f"localhost{suffix}")
    if len(hosts) != 1 or hosts[0] not in allowed:
        return False
    if headers.get("sec-fetch-site") not in (None, "none", "same-origin"):
        return False
    # 浏览器直接导航、同源 GET 和启动器探活可以不发送 Origin。
    origins = headers.getlist("origin")
    return not origins or origins == [f"http://{hosts[0]}"]


class LocalOnly:
    def __init__(self, api: ASGIApp):
        self.api = api
        self.web = Path(os.environ["FRONTEND_DIST_DIR"])

    def _missing_file(self, path: str) -> bool:
        if path.partition("/")[0] == "api":
            return False
        # Windows 下拒绝绝对路径、盘符、UNC 和上级目录。
        if path.startswith("/") or "\\" in path or ":" in path or ".." in path.split("/"):
            return True
        # 缺少的静态资源不能回退到 HTML。
        return (path.startswith("assets/") or "." in path) and not (self.web / path).is_file()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket") and not _same_origin(scope):
            if scope["type"] == "websocket":
                await WebSocketClose(code=1008, reason="invalid origin")(scope, receive, send)
            else:
                await PlainTextResponse("Invalid origin", status_code=403)(scope, receive, send)
            return

        if (
            scope["type"] == "http"
            and scope["method"] in ("GET", "HEAD")
            and self._missing_file(scope["path"].removeprefix("/"))
        ):
            await PlainTextResponse("Not Found", status_code=404)(scope, receive, send)
            return
        await self.api(scope, receive, send)


app = LocalOnly(backend)
