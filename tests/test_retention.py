import importlib.util
import asyncio
import sys
import threading
import time
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def backend_module(monkeypatch):
    # Test the real storage functions without downloading a model or loading credentials.
    import dotenv
    import llama_index.core as core
    import llama_index.core.node_parser as node_parser
    import llama_index.embeddings.huggingface as embeddings
    import llama_index.llms.groq as groq

    monkeypatch.setattr(dotenv, "load_dotenv", lambda *args: None)
    monkeypatch.setattr(core, "Settings", SimpleNamespace())
    monkeypatch.setattr(node_parser, "SentenceSplitter", lambda **kwargs: None)
    monkeypatch.setattr(embeddings, "HuggingFaceEmbedding", lambda **kwargs: None)
    monkeypatch.setattr(groq, "Groq", lambda **kwargs: None)
    path = Path(__file__).resolve().parents[1] / "backend.py"
    spec = importlib.util.spec_from_file_location("test_backend", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_expired_chunks_hidden_and_janitor_deletes_them(backend_module, monkeypatch):
    from qdrant_client import QdrantClient, models

    backend = backend_module
    client = QdrantClient(":memory:")
    client.create_collection(backend.COLLECTION, vectors_config=models.VectorParams(size=2, distance=models.Distance.COSINE))
    monkeypatch.setattr(backend, "get_client", lambda: client)
    now = int(time.time())
    client.upsert(backend.COLLECTION, points=[
        models.PointStruct(id=1, vector=[1.0, 0.0], payload={"group_id": "a", "file_name": "old", "uploaded_at": now - 90000}),
        models.PointStruct(id=2, vector=[1.0, 0.0], payload={"group_id": "a", "file_name": "new", "uploaded_at": now}),
        models.PointStruct(id=3, vector=[1.0, 0.0], payload={"group_id": "b", "file_name": "old", "uploaded_at": now - 90000}),
        models.PointStruct(id=4, vector=[1.0, 0.0], payload={"group_id": "c", "file_name": "new", "uploaded_at": now}),
    ])
    assert backend.list_session_files("a") == ["new"]
    assert not backend.has_documents("b")
    backend.delete_session_documents("a")
    assert client.count(backend.COLLECTION, count_filter=backend._group_filter("a", include_expired=True)).count == 0
    assert client.count(backend.COLLECTION).count == 2
    backend.run_janitor()
    assert client.count(backend.COLLECTION).count == 1
    assert backend.has_documents("c")
    client.close()


def test_worker_runs_periodically_without_requests(backend_module, monkeypatch):
    second_run = threading.Event()
    calls = []

    def cleanup():
        calls.append(True)
        if len(calls) >= 2:
            second_run.set()

    monkeypatch.setattr(backend_module, "run_janitor", cleanup)
    stop, thread = backend_module.start_retention_worker(interval_seconds=0.01)
    try:
        assert second_run.wait(2)
    finally:
        stop.set()
        thread.join(2)
    assert not thread.is_alive()


def test_session_quota_counts_existing_files_and_chunks(backend_module, monkeypatch):
    from qdrant_client import QdrantClient, models

    backend = backend_module
    client = QdrantClient(":memory:")
    client.create_collection(backend.COLLECTION, vectors_config=models.VectorParams(size=2, distance=models.Distance.COSINE))
    monkeypatch.setattr(backend, "get_client", lambda: client)
    monkeypatch.setattr(backend, "MAX_SESSION_FILES", 2)
    monkeypatch.setattr(backend, "MAX_SESSION_BYTES", 100)
    monkeypatch.setattr(backend, "MAX_SESSION_CHUNKS", 3)
    payload = {"group_id": "a", "upload_id": "file1", "file_name": "same.txt", "size_bytes": 60,
               "uploaded_at": int(time.time())}
    client.upsert(backend.COLLECTION, points=[models.PointStruct(id=i, vector=[1.0, 0.0], payload=payload) for i in (1, 2)])
    backend.validate_upload_budget("a", [object()], 40)
    with pytest.raises(ValueError, match="Session document limit"):
        backend.validate_upload_budget("a", [object()], 41)
    with pytest.raises(ValueError, match="Session document limit"):
        backend.validate_upload_budget("a", [object(), object()], 1)
    client.close()


def test_failed_upload_rolls_back_its_partial_points(backend_module, monkeypatch):
    from qdrant_client import QdrantClient, models

    backend = backend_module
    client = QdrantClient(":memory:")
    client.create_collection(backend.COLLECTION, vectors_config=models.VectorParams(size=2, distance=models.Distance.COSINE))
    monkeypatch.setattr(backend, "get_client", lambda: client)
    metadata = {"group_id": "a", "upload_id": "new", "size_bytes": 100, "uploaded_at": int(time.time())}
    old = dict(metadata, upload_id="old")
    client.upsert(backend.COLLECTION, points=[models.PointStruct(id=1, vector=[1.0, 0.0], payload=old)])

    def insert_nodes(nodes):
        client.upsert(backend.COLLECTION, points=[models.PointStruct(id=2, vector=[1.0, 0.0], payload=metadata)])
        raise RuntimeError("failed upsert")

    monkeypatch.setattr(backend, "get_index", lambda: SimpleNamespace(insert_nodes=insert_nodes))
    with pytest.raises(RuntimeError, match="failed upsert"):
        backend.insert_upload_nodes([object()], metadata)
    assert client.count(backend.COLLECTION).count == 1
    assert client.retrieve(backend.COLLECTION, ids=[1])
    client.close()


def test_document_inventory_distinguishes_uploads_with_same_name(backend_module, monkeypatch):
    from qdrant_client import QdrantClient, models

    backend = backend_module
    client = QdrantClient(":memory:")
    client.create_collection(backend.COLLECTION, vectors_config=models.VectorParams(size=2, distance=models.Distance.COSINE))
    monkeypatch.setattr(backend, "get_client", lambda: client)
    base = {"group_id": "a", "file_name": "same.txt", "size_bytes": 60, "uploaded_at": int(time.time()), "page_label": "1"}
    client.upsert(backend.COLLECTION, points=[
        models.PointStruct(id=1, vector=[1.0, 0.0], payload=dict(base, upload_id="first")),
        models.PointStruct(id=2, vector=[1.0, 0.0], payload=dict(base, upload_id="first")),
        models.PointStruct(id=3, vector=[1.0, 0.0], payload=dict(base, upload_id="second")),
        models.PointStruct(id=4, vector=[1.0, 0.0], payload=base),
    ])
    docs = {d["document_id"]: d for d in backend.list_session_documents("a")}
    assert len(docs) == 3 and docs["first"]["chunks"] == 2 and docs["second"]["chunks"] == 1
    assert backend.document_identity(base, "a") in docs
    assert backend.list_session_files("a") == ["same.txt"]
    client.close()


def test_cloud_failure_does_not_open_local_storage(backend_module, monkeypatch):
    monkeypatch.setenv("QDRANT_MODE", "cloud")
    monkeypatch.setenv("qdrant_endpoint", "https://unavailable.example")
    calls = []

    def fail():
        raise OSError("unreachable")

    client = SimpleNamespace(get_collections=fail, close=lambda: calls.append("closed"))
    monkeypatch.setattr(backend_module, "QdrantClient", lambda **kwargs: client)
    monkeypatch.setattr(backend_module, "_open_local", lambda path: calls.append("local"))
    with pytest.raises(backend_module.StorageUnavailable, match="remote Qdrant"):
        backend_module.get_client()
    assert calls == ["closed"]


def test_locked_local_storage_does_not_create_alternate_directory(backend_module, monkeypatch, tmp_path):
    calls = []

    def locked(path):
        calls.append(path)
        raise RuntimeError("already accessed")

    monkeypatch.setattr(backend_module, "QdrantClient", locked)
    path = str(tmp_path / "locked")
    with pytest.raises(backend_module.StorageUnavailable, match="local Qdrant"):
        backend_module._open_local(path)
    assert calls == [path]


def test_v2_uses_configured_similarity_cutoff(backend_module, monkeypatch):
    monkeypatch.setitem(sys.modules, "backend", backend_module)
    monkeypatch.setattr(backend_module, "SIMILARITY_CUTOFF", 0.65)
    monkeypatch.setenv("SEEKAI_PIPELINE", "v2")
    assert backend_module.get_pipeline().cfg.similarity_cutoff == 0.65


def test_storage_shutdown_releases_original_local_directory(backend_module, monkeypatch, tmp_path):
    backend = backend_module
    monkeypatch.setenv("QDRANT_MODE", "local")
    monkeypatch.setenv("QDRANT_LOCAL_PATH", str(tmp_path / "vectors"))
    assert backend.get_client().get_collections().collections == []
    backend.close_storage()
    try:
        assert backend.get_client().get_collections().collections == []
    finally:
        backend.close_storage()


@pytest.fixture
def api_module(backend_module, monkeypatch):
    monkeypatch.setenv("SEEKAI_API_KEY", "")
    monkeypatch.setitem(sys.modules, "backend", backend_module)
    spec = importlib.util.spec_from_file_location("api_test", Path(__file__).resolve().parents[1] / "api.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_upload_does_not_block_other_http_requests(api_module, monkeypatch):
    import httpx

    entered, release = threading.Event(), threading.Event()

    def ingest(*args, **kwargs):
        entered.set()
        assert release.wait(5), "Upload blocked concurrent HTTP requests"
        return {"chunks": 1}

    monkeypatch.setattr(api_module, "upsert_documents", ingest)

    async def check():
        transport = httpx.ASGITransport(app=api_module.app, client=("127.0.0.1", 1234))
        async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
            upload = asyncio.create_task(client.post(f"/sessions/{uuid.uuid4()}/documents", files={"file": ("test.txt", b"text")}))
            try:
                assert await asyncio.to_thread(entered.wait, 2)
                assert (await asyncio.wait_for(client.post("/sessions"), 2)).status_code == 200
                assert not upload.done()
            finally:
                release.set()
            assert (await upload).status_code == 200

    asyncio.run(check())


def test_health_reports_configured_storage_failure_as_503(api_module, backend_module, monkeypatch):
    import httpx
    from seekai.config import V2

    monkeypatch.setattr(backend_module, "get_pipeline", lambda: SimpleNamespace(cfg=V2))

    def fail():
        raise backend_module.StorageUnavailable("Configured store unavailable")

    monkeypatch.setattr(api_module, "check_storage", fail)

    async def check():
        transport = httpx.ASGITransport(app=api_module.app, client=("127.0.0.1", 1234))
        async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
            response = await client.get("/health")
            assert response.status_code == 503 and "Configured store unavailable" in response.json()["detail"]

    asyncio.run(check())
