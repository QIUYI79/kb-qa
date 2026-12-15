"""pytest 全局 fixture。

分两层，别混：
- 单元层：各 test_*.py 自己建内存 chroma / 临时 sqlite，不依赖网络，默认全跑
- e2e 层：test_isolation_api.py 打真实 uvicorn，靠下面的 api_base / tokens

e2e 为什么不用 TestClient：
  TestClient 走的是同进程 ASGI 调用，绕过真实 socket、线程池和进程级状态。
  越权这类问题恰恰容易藏在"真实进程"里（本次就踩到一次：旧 uvicorn 被 Ctrl+C
  打断后残留状态，chat 返回 500，TestClient 完全复现不出来）。
"""
import os

import httpx
import pytest

API_BASE = os.getenv("KB_API_BASE", "http://127.0.0.1:8000")
_PASSWORD = os.getenv("KB_TEST_PASSWORD", "123456")


@pytest.fixture(scope="session")
def api_base() -> str:
    try:
        httpx.get(f"{API_BASE}/openapi.json", timeout=3.0)
    except Exception:
        pytest.skip(f"{API_BASE} 不可达，跳过 e2e（先起 uvicorn 再跑）")
    return API_BASE


@pytest.fixture(scope="session")
def tokens(api_base: str) -> dict:
    """真实登录换 token。不用手搓假 token，否则测不到鉴权链路本身。"""
    out = {}
    with httpx.Client(base_url=api_base, timeout=30.0) as client:
        for user in ("alice", "bob"):
            r = client.post("/api/auth/login",
                            json={"username": user, "password": _PASSWORD})
            if r.status_code != 200:
                pytest.skip(f"登录 {user} 失败: {r.status_code} {r.text[:80]}")
            out[user] = {"Authorization": f"Bearer {r.json()['access_token']}"}
    return out


@pytest.fixture(scope="session")
def api(api_base: str):
    with httpx.Client(base_url=api_base, timeout=60.0) as client:
        yield client