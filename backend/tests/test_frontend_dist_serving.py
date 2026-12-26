"""可选静态前端托管单元测试（便携版单进程模式，无网络、无 LLM）。"""

from __future__ import annotations

import sys
from pathlib import Path

_BACKEND = Path(__file__).resolve().parents[1]
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import _mount_frontend_dist


def _make_app(dist_dir: Path, monkeypatch) -> FastAPI:
    monkeypatch.setenv("FRONTEND_DIST_DIR", str(dist_dir))
    app = FastAPI()

    @app.get("/api/ping")
    def ping():
        return {"ok": True}

    _mount_frontend_dist(app)
    return app


def test_serves_index_static_and_spa_fallback(tmp_path: Path, monkeypatch):
    dist = tmp_path / "web"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (dist / "index.html").write_text("<html>SPA</html>", encoding="utf-8")
    (assets / "app.js").write_text("console.log('ok');", encoding="utf-8")

    client = TestClient(_make_app(dist, monkeypatch))

    r_root = client.get("/")
    assert r_root.status_code == 200
    assert "SPA" in r_root.text
    assert r_root.headers.get("cache-control") == "no-store"

    r_asset = client.get("/assets/app.js")
    assert r_asset.status_code == 200
    assert "console.log('ok');" in r_asset.text

    # 前端 history 路由回退到 index.html
    r_spa = client.get("/learn/modeler_lp_01")
    assert r_spa.status_code == 200
    assert "SPA" in r_spa.text

    # 已有 /api 路由不受影响
    assert client.get("/api/ping").json() == {"ok": True}

    # 未知 /api 路径返回 404 JSON，不吞成 HTML
    r_missing_api = client.get("/api/does-not-exist")
    assert r_missing_api.status_code == 404
    assert r_missing_api.json() == {"detail": "Not Found"}


def test_rejects_path_traversal(tmp_path: Path, monkeypatch):
    dist = tmp_path / "web"
    dist.mkdir()
    (dist / "index.html").write_text("<html>SPA</html>", encoding="utf-8")
    secret = tmp_path / "secret.txt"
    secret.write_text("top-secret", encoding="utf-8")

    client = TestClient(_make_app(dist, monkeypatch))

    r = client.get("/%2e%2e/secret.txt")
    assert "top-secret" not in r.text
    assert r.status_code in (400, 404)


def test_noop_without_env_var(monkeypatch):
    monkeypatch.delenv("FRONTEND_DIST_DIR", raising=False)
    app = FastAPI()
    _mount_frontend_dist(app)
    client = TestClient(app)
    assert client.get("/").status_code == 404
