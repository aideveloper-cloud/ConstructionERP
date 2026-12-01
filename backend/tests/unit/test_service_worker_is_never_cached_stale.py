"""The service worker must reach browsers fresh after every redeploy.

``sw.js`` keeps its name from build to build while its content changes. Served
without a Cache-Control, the CDN in front of production (Cloudflare) applied its
4-hour default, so after a redeploy browsers kept installing the previous worker,
and that worker kept serving the previous app shell from its precache. Staff saw
a screen that had already been replaced on the server.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import cli_static


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>app</title>", encoding="utf-8")
    (dist / "sw.js").write_text("self.addEventListener('install', () => {});\n", encoding="utf-8")
    (dist / "registerSW.js").write_text("navigator.serviceWorker.register('/sw.js');\n", encoding="utf-8")
    (dist / "manifest.webmanifest").write_text('{"name": "KGF"}', encoding="utf-8")
    (dist / "robots.txt").write_text("User-agent: *\n", encoding="utf-8")

    monkeypatch.setattr(cli_static, "get_frontend_dir", lambda: dist)
    app = FastAPI()
    cli_static.mount_frontend(app)
    return TestClient(app)


@pytest.mark.parametrize("path", ["/sw.js", "/registerSW.js", "/manifest.webmanifest"])
def test_fixed_name_build_files_always_revalidate(client: TestClient, path: str) -> None:
    r = client.get(path)
    assert r.status_code == 200
    assert r.headers.get("cache-control") == "no-cache"


def test_the_service_worker_keeps_its_javascript_type(client: TestClient) -> None:
    assert "javascript" in client.get("/sw.js").headers["content-type"]


def test_other_root_files_keep_their_default_caching(client: TestClient) -> None:
    assert "cache-control" not in client.get("/robots.txt").headers
