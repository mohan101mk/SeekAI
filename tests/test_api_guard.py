import asyncio

import httpx
from fastapi import FastAPI, Request

from seekai.api_guard import RequestGuard


def app_with_guard(key="", concurrent_limit=4):
    app = FastAPI()
    app.add_middleware(RequestGuard, api_key=key, upload_bytes=100, concurrent_limit=concurrent_limit)

    @app.post("/sessions/test/query")
    async def query(request: Request):
        return {"size": len(await request.body())}

    return app


def test_remote_requests_require_configured_key():
    async def check():
        transport = httpx.ASGITransport(app=app_with_guard(), client=("192.0.2.1", 1234))
        async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
            assert (await client.post("/sessions/test/query")).status_code == 403
        transport = httpx.ASGITransport(app=app_with_guard("secret"), client=("192.0.2.1", 1234))
        async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
            assert (await client.post("/sessions/test/query")).status_code == 401
            assert (await client.post("/sessions/test/query", headers={"X-API-Key": "wrong"})).status_code == 401
            assert (await client.post("/sessions/test/query", headers={"X-API-Key": "secret"})).status_code == 200
    asyncio.run(check())


def test_rate_and_body_limits_apply_to_local_requests():
    async def check():
        transport = httpx.ASGITransport(app=app_with_guard(), client=("127.0.0.1", 1234))
        async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
            assert (await client.post("/sessions/test/query", headers={"Origin": "https://untrusted.example"})).status_code == 403
            assert (await client.post("/sessions/test/query", headers={"Host": "untrusted.example"})).status_code == 403
            assert (await client.post("/sessions/test/query", content=b"x" * (128 * 1024 + 1))).status_code == 413

            async def chunks():
                yield b"x" * (64 * 1024)
                yield b"x" * (64 * 1024 + 1)

            assert (await client.post("/sessions/test/query", content=chunks())).status_code == 413
            for _ in range(11):
                assert (await client.post("/sessions/test/query")).status_code == 200
            response = await client.post("/sessions/test/query")
            assert response.status_code == 429 and response.headers["Retry-After"] == "60"
    asyncio.run(check())


def test_heavy_request_concurrency_is_bounded():
    async def check():
        entered, release = asyncio.Event(), asyncio.Event()
        app = FastAPI()
        app.add_middleware(RequestGuard, api_key="", upload_bytes=100, concurrent_limit=1)

        @app.post("/sessions/test/query")
        async def query():
            entered.set()
            await release.wait()
            return {"ok": True}

        transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 1234))
        async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
            first = asyncio.create_task(client.post("/sessions/test/query"))
            await entered.wait()
            try:
                assert (await client.post("/sessions/test/query")).status_code == 429
            finally:
                release.set()
            assert (await first).status_code == 200
            assert (await client.post("/sessions/test/query")).status_code == 200
    asyncio.run(check())
