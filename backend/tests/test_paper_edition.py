"""论文版真实接口回归，替换模型调用以便无密钥离线运行。"""

from fastapi.testclient import TestClient

from app.api import tasks
from app.config import get_settings
from app.main import app


def test_paper_routes():
    with TestClient(app) as client:
        for path in ("profile", "learning/quiz/mistakes"):
            assert client.get(f"/api/{path}").status_code == 404
        assert client.post("/api/chat", json={}).status_code == 404
        assert client.post("/api/tasks", json={"mode": "teach", "problem": "x"}).status_code == 422
        assert client.get("/api/knowledge/methods").json()[0]["name"]


def test_linear_problem(monkeypatch):
    monkeypatch.setattr(tasks, "get_active_api_key", lambda *_: {"key": "stub"})
    monkeypatch.setattr(tasks, "_run_orchestrator_sync", lambda *_: None)
    data = b"x,y\n1,3\n2,5\n3,7\n"
    with TestClient(app) as client:
        file = client.post("/api/files/upload", files={"file": ("linear.csv", data)}).json()
        try:
            assert client.get(file["url"]).content == data
            query = "拟合直线并预测 x=4 时的 y"
            task = client.post("/api/tasks", json={"problem": query, "files": [file]}).json()
            path = "/api/tasks/" + task["task_id"]
            try:
                result = client.get(path).json()
                assert result["mode"] == "execute"
                for text in (query, "linear.csv", "3 行 × 2 列"):
                    assert text in result["problem"]
            finally:
                client.delete(path)
        finally:
            (get_settings().project_root / "data/uploads" / file["stored_name"]).unlink(missing_ok=True)
