"""使用真正的 FastAPI 便携入口验证 Windows 桌面模式。"""

import secrets
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

ORIGIN = "http://127.0.0.1:51234"
SOCKET = "ws://127.0.0.1:51234/api/ws/task/no-such-task"


@pytest.fixture
def client(tmp_path, monkeypatch):
    dist = tmp_path / "数学建模" / "web"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<title>MathModelAgent</title>", encoding="utf-8")
    (dist / "assets/app.js").write_text("export default 1", encoding="utf-8")
    (dist.parent / "private.txt").write_text("private", encoding="utf-8")
    monkeypatch.setenv("FRONTEND_DIST_DIR", str(dist))
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "backend"))

    from app.config import get_settings
    from app.main import create_app
    from local_app import LocalOnly

    monkeypatch.setattr(get_settings(), "jwt_secret", secrets.token_hex(32))
    with TestClient(LocalOnly(create_app()), base_url=ORIGIN) as browser:
        yield browser


def test_spa_assets_and_api(client):
    for path in ("/", "/learn/unit1", "/solution"):
        assert client.get(path).text == "<title>MathModelAgent</title>"
    script = client.get("/assets/app.js")
    assert script.text == "export default 1"
    assert script.headers["content-type"].startswith("text/javascript")
    assert client.get("/api/health", headers={"Origin": ORIGIN}).json()["status"] == "ok"
    missing = client.get("/api/missing")
    assert missing.status_code == 404
    assert missing.headers["content-type"] == "application/json"
    for path in (
        "/assets/missing.js",
        "/assets/missing",
        "/%2e%2e/private.txt",
        "/C:/private.txt",
    ):
        assert client.get(path).status_code == 404


@pytest.mark.parametrize(
    "headers",
    [
        {"Host": "external.example:51234"},
        {"Host": "127.0.0.1:8002"},
        {"Origin": "http://localhost:5174"},
        {"Origin": "https://external.example"},
        {"Origin": "null"},
        {"Sec-Fetch-Site": "cross-site"},
    ],
)
def test_foreign_requests_rejected(client, headers):
    assert client.get("/api/health", headers=headers).status_code == 403
    with (
        pytest.raises(WebSocketDisconnect) as exc,
        client.websocket_connect(SOCKET, headers=headers),
    ):
        pytest.fail("不应接受跨站连接")
    assert exc.value.code == 1008
    assert exc.value.reason == "invalid origin"


def test_local_websocket_reaches_task_ownership_check(client):
    with (
        pytest.raises(WebSocketDisconnect) as exc,
        client.websocket_connect(SOCKET, headers={"Origin": ORIGIN}),
    ):
        pytest.fail("不应订阅不存在的任务")
    assert exc.value.code == 1008
    assert exc.value.reason == "task not found or not yours"
