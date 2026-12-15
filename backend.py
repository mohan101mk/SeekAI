"""
SeekAI backend: ingestion, retrieval and grounded generation.

Two pipelines share this module's storage and API (see seekai/ for v2):

v2 (default, SEEKAI_PIPELINE=v2)
  Ingest:  layout-aware parse (line rebuild, margin notes, tables, OCR fallback)
           -> section-aware chunks with section headers -> bge-small -> Qdrant
  Query:   condense -> route -> dense + BM25 (RRF) -> LLM answers as JSON claims
           quoting the context -> deterministic verifier -> calibrated confidence
           -> cited answer, or a refusal

legacy (SEEKAI_PIPELINE=legacy), the original:
Ingest:   file -> SimpleDirectoryReader -> SentenceSplitter (512 tok, 64 overlap)
          -> bge-small-en-v1.5 (384-dim) -> Qdrant (one shared collection,
          every chunk tagged with group_id / file_name / uploaded_at)
Query:    (optional) condense follow-up with chat history -> embed query
          -> filtered top-k search in Qdrant (group_id must match)
          -> similarity cut-off -> Groq LLM with a strict grounded prompt
          -> answer + source citations + latency breakdown
"""

import logging
import os
import time
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Iterator, Optional, Union

from dotenv import load_dotenv
from llama_index.core import (
    PromptTemplate,
    Settings,
    SimpleDirectoryReader,
    StorageContext,
    VectorStoreIndex,
    get_response_synthesizer,
)
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.postprocessor import SimilarityPostprocessor
from llama_index.core.vector_stores.types import (
    FilterOperator,
    MetadataFilter,
    MetadataFilters,
)
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.groq import Groq
from llama_index.vector_stores.qdrant import QdrantVectorStore
from qdrant_client import QdrantClient, models

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

log = logging.getLogger("seekai")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")

# --- Configuration ---------------------------------------------------------
COLLECTION = "user_data_cluster"
EMBED_MODEL = "BAAI/bge-small-en-v1.5"  # 384-dim, fast on CPU
LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
CHUNK_SIZE = 512  # tokens per chunk
CHUNK_OVERLAP = 64  # keeps sentences that straddle a boundary retrievable
TOP_K = 3
# bge cosine scores for unrelated text usually sit below ~0.4; anything under
# the cut-off is treated as "not in the document" instead of being sent to the LLM.
SIMILARITY_CUTOFF = float(os.getenv("SIMILARITY_CUTOFF", "0.4"))
HISTORY_TURNS = 3  # how many previous Q/A pairs are used to rewrite follow-ups
MAX_FILE_MB = 20
SUPPORTED_EXTENSIONS = (".pdf", ".txt", ".docx", ".csv", ".md", ".html", ".json", ".pptx")

NOT_FOUND = "I cannot find the answer in your document."
NO_DOCUMENTS = "No document uploaded yet. Please upload a document first."

# Only these metadata keys are shown to the embedding model / LLM. Everything
# else (group_id UUIDs, timestamps, file paths) is noise that would pollute the
# embeddings and waste prompt tokens, but is still stored for filtering.
VISIBLE_METADATA = {"file_name", "page_label"}

QA_PROMPT = PromptTemplate(
    "You are SeekAI, a precise assistant that answers questions about the user's documents.\n"
    "Context from the user's documents (each block starts with its file name / page):\n"
    "---------------------\n"
    "{context_str}\n"
    "---------------------\n"
    "Rules:\n"
    "1. Answer using ONLY the context above. Do not use outside knowledge.\n"
    "2. If the context does not contain the answer, reply exactly: "
    f"'{NOT_FOUND}'\n"
    "3. Be concise. Use bullet points for lists. Quote exact figures and names from the context.\n"
    "4. When it helps, mention which file/page the information came from.\n"
    "Question: {query_str}\n"
    "Answer: "
)

CONDENSE_PROMPT = PromptTemplate(
    "Given the conversation below and a follow-up question, rewrite the follow-up "
    "as a standalone question that can be understood without the conversation. "
    "Resolve pronouns like 'it', 'they', 'that' using the conversation. "
    "If the follow-up is already standalone, return it unchanged. "
    "Output ONLY the rewritten question.\n\n"
    "Conversation:\n{history}\n\n"
    "Follow-up question: {question}\n"
    "Standalone question: "
)

# --- One-time model / client setup -----------------------------------------
Settings.embed_model = HuggingFaceEmbedding(model_name=EMBED_MODEL)
Settings.llm = Groq(model=LLM_MODEL, api_key=os.getenv("groq"))
Settings.node_parser = SentenceSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)


@lru_cache(maxsize=1)
def get_client() -> QdrantClient:
    """
    Single shared Qdrant client (connection pooling, no reconnect per request).

    QDRANT_MODE=local stores vectors on disk (./qdrant_data) - handy for offline
    development and demos. Otherwise the Qdrant Cloud cluster from .env is used.
    """
    path = os.getenv("QDRANT_LOCAL_PATH", os.path.join(os.path.dirname(os.path.abspath(__file__)), "qdrant_data"))
    if os.getenv("QDRANT_MODE", "cloud").lower() == "local" or not os.getenv("qdrant_endpoint"):
        return _open_local(path)
    client = QdrantClient(url=os.getenv("qdrant_endpoint"), api_key=os.getenv("qdrant_api"), timeout=30)
    try:
        client.get_collections()  # fail fast if the cluster is gone or unreachable
        return client
    except Exception as exc:  # deleted/suspended cluster, bad key, network
        log.warning("Qdrant Cloud unreachable (%s); falling back to local Qdrant at %s", type(exc).__name__, path)
        client.close()
        return _open_local(path)


def _open_local(path: str) -> QdrantClient:
    """
    Open embedded Qdrant once per process.

    Embedded Qdrant locks its folder, and Streamlit re-imports this module when the
    code changes (e.g. a redeploy), which would otherwise open a second client on the
    same folder and fail. The registry lives on the qdrant_client module, which is not
    re-imported, so a reloaded backend reuses the live client.
    """
    import qdrant_client as _qc

    registry = _qc.__dict__.setdefault("_seekai_local_clients", {})
    if path in registry:
        return registry[path]
    try:
        client = QdrantClient(path=path)
        log.info("Using local Qdrant at %s", path)
    except RuntimeError as exc:
        if "already accessed" not in str(exc):
            raise
        # Locked by a client this process can no longer reach (opened before the registry
        # existed). Start a fresh folder rather than fail every request.
        alt = f"{path}-{os.getpid()}-{int(time.time())}"
        log.warning("Qdrant folder %s is locked; using %s instead", path, alt)
        client = QdrantClient(path=alt)
    registry[path] = client
    return client


@lru_cache(maxsize=1)
def get_index() -> VectorStoreIndex:
    vector_store = QdrantVectorStore(client=get_client(), collection_name=COLLECTION)
    return VectorStoreIndex.from_vector_store(vector_store=vector_store)


# Kept for backwards compatibility with older imports.
def initialize_backend() -> QdrantClient:
    return get_client()


def _collection_exists() -> bool:
    return get_client().collection_exists(COLLECTION)


_payload_indexes_ready = False


def _ensure_payload_indexes() -> None:
    """Index group_id (keyword) and uploaded_at (integer) so filters stay fast as data grows."""
    global _payload_indexes_ready
    if _payload_indexes_ready or not _collection_exists():
        return
    client = get_client()
    existing = client.get_collection(COLLECTION).payload_schema or {}
    for field_name, schema in (
        ("group_id", models.PayloadSchemaType.KEYWORD),
        ("uploaded_at", models.PayloadSchemaType.INTEGER),
    ):
        if field_name not in existing:
            client.create_payload_index(COLLECTION, field_name=field_name, field_schema=schema)
            log.info("Created payload index on %s", field_name)
    _payload_indexes_ready = True


def _group_filter(group_id: str) -> models.Filter:
    return models.Filter(
        must=[models.FieldCondition(key="group_id", match=models.MatchValue(value=group_id))]
    )


# --- Ingestion ---------------------------------------------------------------
@lru_cache(maxsize=1)
def get_pipeline():
    """
    The active pipeline. SEEKAI_PIPELINE=v2 (default) uses layout-aware parsing, section
    chunks, hybrid retrieval and verified claims; SEEKAI_PIPELINE=legacy is the original.
    """
    from seekai.config import PRESETS
    from seekai.pipeline import Pipeline

    name = os.getenv("SEEKAI_PIPELINE", "v2").lower()
    return Pipeline(PRESETS.get(name, PRESETS["v2"]))


def _is_legacy() -> bool:
    return get_pipeline().cfg.name == "legacy"


def _check_upload(file_path: str, file_name: str) -> float:
    ext = os.path.splitext(file_name)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Supported: {', '.join(SUPPORTED_EXTENSIONS)}")
    size_mb = os.path.getsize(file_path) / (1024 * 1024)
    if size_mb > MAX_FILE_MB:
        raise ValueError(f"File is {size_mb:.1f} MB; the limit is {MAX_FILE_MB} MB.")
    return size_mb


def upsert_documents(file_path: str, group_id: str, file_name: Optional[str] = None) -> dict:
    """
    Parse a file, chunk it, embed the chunks and store them in Qdrant tagged with
    the session's group_id. Returns stats for the UI / API.

    file_name is the user's original file name (uploads are written to a random
    temp path, which must not leak into citations).
    """
    file_name = file_name or os.path.basename(file_path)
    _check_upload(file_path, file_name)
    return get_pipeline().ingest(file_path, group_id, file_name)


def _legacy_upsert(file_path: str, group_id: str, file_name: str) -> dict:
    """The original ingestion: SimpleDirectoryReader -> 512/64 sentence chunks."""
    size_mb = _check_upload(file_path, file_name)
    t0 = time.perf_counter()
    documents = SimpleDirectoryReader(input_files=[file_path]).load_data()
    documents = [d for d in documents if d.text and d.text.strip()]
    if not documents:
        raise ValueError(
            "No extractable text found. If this is a scanned PDF/image, it needs OCR first."
        )

    uploaded_at = int(time.time())
    for doc in documents:
        doc.metadata["group_id"] = group_id
        doc.metadata["file_name"] = file_name
        doc.metadata["uploaded_at"] = uploaded_at
        hidden = [k for k in doc.metadata if k not in VISIBLE_METADATA]
        doc.excluded_embed_metadata_keys = hidden
        doc.excluded_llm_metadata_keys = hidden
    parse_s = time.perf_counter() - t0

    nodes = Settings.node_parser.get_nodes_from_documents(documents)
    t1 = time.perf_counter()
    get_index().insert_nodes(nodes)  # embeds + upserts in batches
    embed_s = time.perf_counter() - t1
    _ensure_payload_indexes()

    stats = {
        "file_name": file_name,
        "pages": len(documents),
        "chunks": len(nodes),
        "size_mb": round(size_mb, 2),
        "parse_s": round(parse_s, 2),
        "embed_upsert_s": round(embed_s, 2),
        "total_s": round(time.perf_counter() - t0, 2),
    }
    log.info("Ingested %s", stats)
    return stats


# --- Querying ----------------------------------------------------------------
@dataclass
class Source:
    file_name: str
    page: Optional[str]
    score: float
    text: str


@dataclass
class QueryResult:
    answer: Union[str, Iterator[str]]  # an iterator when stream=True
    sources: list = field(default_factory=list)
    timings_ms: dict = field(default_factory=dict)  # filled in as the stream is consumed
    standalone_question: Optional[str] = None
    # v2 only: the verified claims behind the answer, the calibrated confidence and the route
    claims: list = field(default_factory=list)
    confidence: Optional[float] = None
    route: Optional[str] = None
    refusal_reason: Optional[str] = None  # gate | cutoff | llm | unverified | critic | low_confidence
    threshold: Optional[float] = None     # the calibrated confidence threshold in force


def has_documents(group_id: str) -> bool:
    if not _collection_exists():
        return False
    return get_client().count(COLLECTION, count_filter=_group_filter(group_id), exact=True).count > 0


def condense_question(question: str, history: Optional[list]) -> str:
    """
    Context management: rewrite a follow-up ("what about its price?") into a
    standalone question using the last few turns, so retrieval gets a query
    that actually contains the subject. Skipped when there is no history.
    """
    if not history:
        return question
    recent = history[-HISTORY_TURNS * 2 :]
    lines = [f"{m['role'].capitalize()}: {m['content'][:500]}" for m in recent]
    rewritten = Settings.llm.complete(
        CONDENSE_PROMPT.format(history="\n".join(lines), question=question)
    ).text.strip()
    return rewritten or question


def answer_question(
    question: str,
    group_id: str,
    history: Optional[list] = None,
    stream: bool = False,
) -> QueryResult:
    """Retrieve from this session's chunks only and generate a grounded, cited answer."""
    if not _is_legacy():
        return _answer_v2(question, group_id, history, stream)
    timings = {}
    t_start = time.perf_counter()

    if not has_documents(group_id):
        return QueryResult(answer=NO_DOCUMENTS, timings_ms=timings)

    t = time.perf_counter()
    standalone = condense_question(question, history)
    if history:
        timings["condense"] = round((time.perf_counter() - t) * 1000)

    # Retrieval (query embedding + filtered vector search)
    t = time.perf_counter()
    retriever = get_index().as_retriever(
        filters=MetadataFilters(
            filters=[MetadataFilter(key="group_id", value=group_id, operator=FilterOperator.EQ)]
        ),
        similarity_top_k=TOP_K,
    )
    nodes = retriever.retrieve(standalone)
    timings["retrieval"] = round((time.perf_counter() - t) * 1000)

    nodes = SimilarityPostprocessor(similarity_cutoff=SIMILARITY_CUTOFF).postprocess_nodes(nodes)
    sources = [
        Source(
            file_name=n.node.metadata.get("file_name", "unknown"),
            page=n.node.metadata.get("page_label"),
            score=round(float(n.score or 0.0), 3),
            text=n.node.get_content(),
        )
        for n in nodes
    ]

    if not nodes:
        timings["total"] = round((time.perf_counter() - t_start) * 1000)
        return QueryResult(NOT_FOUND, [], timings, standalone)

    # Generation - reuse the nodes we already retrieved (no second search).
    synthesizer = get_response_synthesizer(text_qa_template=QA_PROMPT, streaming=stream)
    t_gen = time.perf_counter()
    response = synthesizer.synthesize(standalone, nodes=nodes)

    if not stream:
        timings["generation"] = round((time.perf_counter() - t_gen) * 1000)
        timings["total"] = round((time.perf_counter() - t_start) * 1000)
        answer = str(response).strip()
        return QueryResult(answer, [] if answer.startswith(NOT_FOUND) else sources, timings, standalone)

    def token_stream() -> Iterator[str]:
        first = True
        for token in response.response_gen:
            if first:
                timings["first_token"] = round((time.perf_counter() - t_start) * 1000)
                first = False
            yield token
        timings["generation"] = round((time.perf_counter() - t_gen) * 1000)
        timings["total"] = round((time.perf_counter() - t_start) * 1000)

    return QueryResult(token_stream(), sources, timings, standalone)


def _answer_v2(question: str, group_id: str, history: Optional[list], stream: bool) -> QueryResult:
    r = get_pipeline().answer(question, group_id, history)
    from seekai.pipeline import calibration

    out = QueryResult(r.answer, r.sources, r.timings_ms, r.standalone_question,
                      claims=r.claims, confidence=r.confidence, route=r.route,
                      refusal_reason=r.refusal_reason, threshold=calibration().get("threshold"))
    if stream:
        # Claims are verified before anything is shown, so the answer arrives in one piece.
        def once() -> Iterator[str]:
            out.timings_ms.setdefault("first_token", out.timings_ms.get("total", 0))
            yield r.answer

        out.answer = once()
    return out


def query_documents(prompt: str, group_id: str) -> str:
    """Backwards-compatible wrapper returning only the answer text."""
    return answer_question(prompt, group_id).answer


# --- Housekeeping ------------------------------------------------------------
def list_session_files(group_id: str) -> list:
    if not _collection_exists():
        return []
    names, offset = set(), None
    while True:
        points, offset = get_client().scroll(
            COLLECTION,
            scroll_filter=_group_filter(group_id),
            with_payload=["file_name"],
            limit=256,
            offset=offset,
        )
        names.update(p.payload.get("file_name") for p in points if p.payload)
        if offset is None:
            return sorted(n for n in names if n)


def delete_session_documents(group_id: str) -> None:
    """Right to be forgotten: remove every chunk belonging to this session now."""
    if _collection_exists():
        get_client().delete(COLLECTION, points_selector=models.FilterSelector(filter=_group_filter(group_id)))
        log.info("Deleted all chunks for session %s", group_id[:8])


def run_janitor(max_age_hours: int = 24) -> None:
    """Deletes all document chunks older than max_age_hours (data retention policy)."""
    if not _collection_exists():
        return
    cutoff_time = int(time.time()) - (max_age_hours * 3600)
    try:
        get_client().delete(
            COLLECTION,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[models.FieldCondition(key="uploaded_at", range=models.Range(lt=cutoff_time))]
                )
            ),
        )
        log.info("Janitor removed chunks uploaded before %s", cutoff_time)
    except Exception as e:
        log.warning("Janitor encountered an error: %s", e)
