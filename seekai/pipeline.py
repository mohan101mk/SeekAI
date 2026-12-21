"""
SeekAI pipelines behind one interface, shared by the app (backend.py) and the eval harness.

  pipeline = Pipeline(PRESETS["v2"])
  pipeline.ingest(path, group_id, file_name)        -> stats
  pipeline.answer(question, group_id, history)      -> Result
  pipeline.retrieve(query, group_id, k)             -> ranked Hits   (diagnostics)
  pipeline.parsed_text(path)                        -> what the parser saw (diagnostics)

Query path (v2):
  condense follow-up -> route -> dense + BM25, fused (RRF) -> relevance gate
  -> LLM answers as JSON claims (block id + verbatim quote) -> deterministic verifier
  drops unsupported claims -> calibrated confidence -> answer with [n] citations, or refuse
"""

import json
import logging
import math
import os
import re
import time
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Optional

from . import critic, llm
from .chunking import chunk_document
from .config import PipelineConfig
from .parsing import parse_basic, parse_file
from .router import Route, route_question
from .verification import Claim, verify

log = logging.getLogger("seekai.pipeline")

CALIBRATION_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calibration.json")


@dataclass
class Hit:
    id: str
    text: str
    file_name: str
    page: Optional[str]
    section: str = ""
    kind: str = "text"
    dense: Optional[float] = None
    bm25: Optional[float] = None
    score: float = 0.0
    seq: Optional[int] = None     # position of the chunk within its document (section chunker)
    document_id: Optional[str] = None


@dataclass
class Result:
    answer: str
    sources: list = field(default_factory=list)          # backend.Source, what the user sees
    timings_ms: dict = field(default_factory=dict)
    standalone_question: Optional[str] = None
    context: list = field(default_factory=list)          # Hits the LLM saw
    claims: list = field(default_factory=list)           # dicts, verified or not
    confidence: Optional[float] = None
    route: Optional[str] = None
    refused: bool = False
    refusal_reason: Optional[str] = None                 # no_documents | gate | cutoff | llm | unverified | low_confidence
    features: dict = field(default_factory=dict)
    candidate: str = ""                                  # the answer before the confidence threshold (diagnostics)


# --------------------------------------------------------------------------- BM25
_STOP = set("a an the of to in on for and or by with as at is are be been this that which who whom whose what when "
            "where how why it its from under shall may any such case per".split())


def _tokens(text: str) -> list:
    return [t for t in re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower()) if t not in _STOP]


class BM25:
    def __init__(self, docs: list, k1: float = 1.4, b: float = 0.75):
        self.docs = [_tokens(d) for d in docs]
        self.k1, self.b = k1, b
        self.avg = sum(map(len, self.docs)) / max(1, len(self.docs))
        df = {}
        for d in self.docs:
            for t in set(d):
                df[t] = df.get(t, 0) + 1
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        self.tf = [{} for _ in self.docs]
        for i, d in enumerate(self.docs):
            for t in d:
                self.tf[i][t] = self.tf[i].get(t, 0) + 1

    def scores(self, query: str) -> list:
        q = _tokens(query)
        out = []
        for i, d in enumerate(self.docs):
            s, norm = 0.0, self.k1 * (1 - self.b + self.b * len(d) / (self.avg or 1))
            for t in q:
                f = self.tf[i].get(t)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + norm)
            out.append(s)
        return out


# --------------------------------------------------------------------------- prompts
CLAIMS_PROMPT = """You answer questions about the user's documents using ONLY the numbered context blocks below.

Context:
{blocks}

Question: {question}

Reply with a JSON object of this shape:
{{"answerable": true, "claims": [{{"text": "...", "block": 1, "quote": "...", "calc": ""}}]}}

- "text": one short sentence that answers (part of) the question.
- "block": the number of the context block that supports it.
- "quote": the exact words from that block that support the claim, copied verbatim (5 to 40 words, keep odd spellings and OCR errors as they are).
- "calc": only when the claim states a number you computed, the arithmetic, e.g. "15+15+15+15=60"; otherwise "".

Rules:
1. Use only the context. If it does not contain the answer, reply {{"answerable": false, "claims": []}}.
2. If the question assumes something the context contradicts, the first claim must state what the context actually says.
3. Copy figures exactly as the context gives them (e.g. "forty-five days", "ten per cent").
4. Give 1 to 4 claims that together fully answer the question. No outside knowledge, no page numbers."""


def _parse_json(text: str) -> dict:
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text or "", re.S)
        if m:
            try:
                data = json.loads(m.group(0))
                return data if isinstance(data, dict) else {}
            except json.JSONDecodeError:
                pass
    return {}


# --------------------------------------------------------------------------- calibration
DEFAULT_CALIBRATION = {
    # logistic model over a few features; refit by `eval.py --calibrate` and saved to calibration.json
    "weights": {"bias": -3.5, "verified_fraction": 3.0, "top_dense": 2.0, "n_verified": 0.0, "answerable": 0.5},
    "threshold": 0.5,
    "source": "hand-set prior (not yet fitted)",
}


@lru_cache(maxsize=1)
def calibration() -> dict:
    try:
        with open(CALIBRATION_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return DEFAULT_CALIBRATION


def confidence(features: dict, cal: Optional[dict] = None) -> float:
    w = (cal or calibration())["weights"]
    z = w.get("bias", 0.0) + sum(w.get(k, 0.0) * float(v) for k, v in features.items() if k != "bias")
    return 1 / (1 + math.exp(-z))


# --------------------------------------------------------------------------- robustness
_CONFUSABLE = {"l": "1", "1": "l", "o": "0", "0": "o", "e": "c", "c": "e", "i": "l", "n": "m", "m": "rn",
               "s": "5", "5": "s", "a": "o", "t": "f", "h": "b", "u": "v", "r": "n"}


def add_ocr_noise(doc, rate: float, seed: int = 13) -> None:
    """Simulated bad scan: swap OCR-confusable characters and drop spaces at the given rate."""
    import random

    rng = random.Random(seed)
    for page in doc.pages:
        for line in page.lines:
            out = []
            for ch in line.text:
                r = rng.random()
                if r < rate * 0.75 and ch.lower() in _CONFUSABLE:
                    out.append(_CONFUSABLE[ch.lower()])
                elif r < rate and ch == " ":
                    continue
                else:
                    out.append(ch)
            line.text = "".join(out)


# --------------------------------------------------------------------------- pipeline
class Pipeline:
    def __init__(self, config: PipelineConfig, llm_model: Optional[str] = None, *, cache_documents: bool = False):
        import backend  # imported lazily: backend dispatches to this module

        self.cfg = config
        self.backend = backend
        self.llm_model = llm_model or backend.LLM_MODEL
        self.cache_documents = cache_documents
        # Only the isolated evaluation harness reuses document-derived data across queries.
        self._bm25 = {} if cache_documents else None
        self._next = {} if cache_documents else None
        self._parsed = {} if cache_documents else None

    # ---------------------------------------------------------------- ingestion
    def _parse(self, path: str):
        key = (path, self.cfg.parser, self.cfg.ocr, self.cfg.noise)
        if self._parsed is None or key not in self._parsed:
            doc = parse_basic(path) if self.cfg.parser == "basic" else parse_file(path, ocr=self.cfg.ocr)
            if self.cfg.noise:
                add_ocr_noise(doc, self.cfg.noise)
            if self._parsed is None:
                return doc
            self._parsed[key] = doc
        return self._parsed[key]

    def parsed_text(self, path: str) -> str:
        return self._parse(path).text

    def ingest(self, path: str, group_id: str, file_name: Optional[str] = None) -> dict:
        b = self.backend
        file_name = file_name or os.path.basename(path)
        if self.cfg.parser == "basic" and self.cfg.chunker == "sentence":
            return b._legacy_upsert(path, group_id, file_name)  # the original pipeline, untouched

        from llama_index.core import Document, Settings
        from llama_index.core.schema import TextNode

        b._check_upload(path, file_name)
        t0 = time.perf_counter()
        doc = self._parse(path)
        doc.file_name = file_name
        parse_s = time.perf_counter() - t0
        if not any(p.text.strip() or p.tables for p in doc.pages):
            raise ValueError("No extractable text found. Scanned pages need OCR "
                             "(pip install -r requirements-ocr.txt).")
        if len(doc.pages) > b.MAX_DOCUMENT_PAGES or len(doc.text) > b.MAX_DOCUMENT_CHARS:
            raise ValueError("Document contains too many pages or too much extracted text.")

        base = b.upload_metadata(group_id, file_name, path)
        base["document_pages"] = len(doc.pages)
        nodes = []
        if self.cfg.chunker == "section":
            tokenizer = Settings.embed_model._model.tokenizer
            def count_tokens(text):
                return len(tokenizer.encode(text, add_special_tokens=False))
            max_tokens = min(self.cfg.chunk_tokens, Settings.embed_model.max_length - tokenizer.num_special_tokens_to_add())
            for seq, c in enumerate(chunk_document(doc, max_tokens=max_tokens, token_counter=count_tokens)):
                meta = dict(base, page_label=str(c.page_start), page_end=c.page_end, section=c.section, kind=c.kind,
                            seq=seq)
                nodes.append(TextNode(text=c.text, metadata=meta))
        else:
            docs = [Document(text=p.text, metadata=dict(base, page_label=str(p.number))) for p in doc.pages if p.text.strip()]
            nodes = Settings.node_parser.get_nodes_from_documents(docs)
        for n in nodes:
            hidden = [k for k in n.metadata if k not in b.VISIBLE_METADATA]
            if self.cfg.chunker == "section":
                hidden = list(n.metadata)  # the chunk header already names the document and section
            n.excluded_embed_metadata_keys = hidden
            n.excluded_llm_metadata_keys = hidden
        t1 = time.perf_counter()
        b.insert_upload_nodes(nodes, base)
        if self._bm25 is not None:
            self._bm25.pop(group_id, None)
        if self._next is not None:
            self._next.pop(group_id, None)
        stats = {
            "file_name": file_name, "document_id": base["upload_id"], "size_bytes": base["size_bytes"],
            "uploaded_at": base["uploaded_at"], "pages": len(doc.pages), "chunks": len(nodes),
            "size_mb": round(os.path.getsize(path) / 1048576, 2), "parse_s": round(parse_s, 2),
            "embed_upsert_s": round(time.perf_counter() - t1, 2), "total_s": round(time.perf_counter() - t0, 2),
            "ocr_pages": doc.ocr_pages, "tables": sum(len(p.tables) for p in doc.pages),
        }
        log.info("Ingested %s", stats)
        return stats

    def _continuation(self, hit: "Hit", group_id: str, limit: int = 600, neighbours: Optional[dict] = None) -> str:
        """If `hit` ends mid-sentence, the start of the next chunk of the same document up to the
        sentence end (skipping the lines the chunks overlap on). "" otherwise."""
        tail = hit.text.rstrip()
        if hit.seq is None or hit.document_id is None or not tail or tail[-1] in ".;:?!)|":
            return ""
        corpus = self._neighbours(group_id) if neighbours is None else neighbours
        nxt = corpus.get((hit.document_id, hit.seq + 1))
        if not nxt:
            return ""
        lines = [l for l in nxt.split("\n") if l.strip()]
        if lines and lines[0].startswith("["):
            lines = lines[1:]  # the "[Document | Section]" header
        last = tail.split("\n")[-1].strip()
        for i, l in enumerate(lines):  # skip the overlap
            if l.strip() == last:
                lines = lines[i + 1:]
                break
        out = ""
        for l in lines:
            out += ("\n" if out else "") + l
            if l.rstrip()[-1:] in ".;:" or len(out) >= limit:
                break
        return ("\n" + out) if out else ""

    def _neighbours(self, group_id: str) -> dict:
        if self._next is not None and group_id in self._next:
            return self._next[group_id]
        neighbours, ambiguous = {}, set()
        for c in self.chunks(group_id):
            if c.seq is None or c.document_id is None:
                continue
            key = (c.document_id, c.seq)
            if key in neighbours:
                ambiguous.add(c.document_id)
            neighbours[key] = c.text
        # Pre-ID uploads can have identical names and timestamps. Their duplicate
        # sequence numbers make continuations ambiguous, so omit the whole group.
        neighbours = {key: text for key, text in neighbours.items() if key[0] not in ambiguous}
        if self._next is not None:
            self._next[group_id] = neighbours
        return neighbours

    # ---------------------------------------------------------------- retrieval
    def chunks(self, group_id: str) -> list:
        from llama_index.core.vector_stores.utils import metadata_dict_to_node

        b = self.backend
        out, offset = [], None
        with b.STORAGE_LOCK:
            if not b._collection_exists():
                return out
            while True:
                pts, offset = b.get_client().scroll(b.COLLECTION, scroll_filter=b._group_filter(group_id),
                                                    with_payload=True, limit=256, offset=offset)
                for pt in pts:
                    node = metadata_dict_to_node(pt.payload)
                    p = pt.payload
                    out.append(Hit(str(pt.id), node.get_content(), p.get("file_name", ""), p.get("page_label"),
                                   p.get("section", ""), p.get("kind", "text"), seq=p.get("seq"),
                                   document_id=b.document_identity(p, group_id)))
                if offset is None:
                    return out

    def _dense(self, query: str, group_id: str, k: int) -> list:
        retriever = self.backend.get_index().as_retriever(
            filters=self.backend.active_metadata_filters(group_id),
            similarity_top_k=k)
        hits = []
        for n in retriever.retrieve(query):
            m = n.node.metadata
            hits.append(Hit(n.node.node_id, n.node.get_content(), m.get("file_name", ""), m.get("page_label"),
                            m.get("section", ""), m.get("kind", "text"), dense=float(n.score or 0.0),
                            score=float(n.score or 0.0), seq=m.get("seq"),
                            document_id=self.backend.document_identity(m, group_id)))
        return hits

    def _lexical(self, query: str, group_id: str, k: int) -> list:
        corpus = self._bm25.get(group_id) if self._bm25 is not None else None
        if corpus is None:
            chunks = self.chunks(group_id)
            corpus = (chunks, BM25([c.text for c in chunks]))
            if self._bm25 is not None:
                self._bm25[group_id] = corpus
        chunks, index = corpus
        scores = index.scores(query)
        order = sorted(range(len(chunks)), key=lambda i: -scores[i])[:k]
        out = []
        for i in order:
            if scores[i] <= 0:
                break
            c = chunks[i]
            out.append(Hit(c.id, c.text, c.file_name, c.page, c.section, c.kind, bm25=scores[i], seq=c.seq,
                           document_id=c.document_id))
        return out

    def retrieve(self, query: str, group_id: str, k: int = 10, route: Optional[Route] = None) -> list:
        with self.backend.STORAGE_LOCK:
            if self.cfg.retrieval == "dense":
                return self._dense(query, group_id, k)
            dense = self._dense(query, group_id, max(k, 20))
            lexical = self._lexical(query, group_id, max(k, 20))
        wl = route.lexical_weight if (route and self.cfg.router) else 1.0
        fused = {}
        for rank, h in enumerate(dense):
            fused[h.id] = h
            h.score = 1 / (60 + rank)
        for rank, h in enumerate(lexical):
            if h.id in fused:
                fused[h.id].bm25 = h.bm25
                fused[h.id].score += wl / (60 + rank)
            else:
                h.score = wl / (60 + rank)
                fused[h.id] = h
        return sorted(fused.values(), key=lambda h: -h.score)[:k]

    # ---------------------------------------------------------------- answering
    def condense(self, question: str, history: Optional[list]) -> str:
        if not history:
            return question
        recent = history[-self.backend.HISTORY_TURNS * 2:]
        lines = [f"{m['role'].capitalize()}: {m['content'][:500]}" for m in recent]
        prompt = self.backend.CONDENSE_PROMPT.format(history="\n".join(lines), question=question)
        out = llm.complete([{"role": "user", "content": prompt}], self.llm_model, max_tokens=600,
                           allow_cache=self.cache_documents).text
        return out.strip() or question

    def select_context(self, hits: list, route: Route) -> list:
        """What the LLM gets to see, from a ranked candidate list."""
        cfg = self.cfg
        if cfg.generation == "text" and cfg.abstain == "cutoff" and cfg.retrieval == "dense":
            return [h for h in hits[: cfg.top_k] if (h.dense or 0) >= cfg.similarity_cutoff]
        k = cfg.top_k + (route.extra_k if cfg.router else 0)
        ctx = hits[:k]
        if cfg.abstain == "cutoff":
            ctx = [h for h in ctx if h.dense is None or h.dense >= cfg.similarity_cutoff]  # bm25-only hits stay
        return ctx

    def answer(self, question: str, group_id: str, history: Optional[list] = None) -> Result:
        b, cfg = self.backend, self.cfg
        t_start = time.perf_counter()
        timings = {}
        if not b.has_documents(group_id):
            return Result(b.NO_DOCUMENTS, refused=True, refusal_reason="no_documents")

        t = time.perf_counter()
        standalone = self.condense(question, history)
        if history:
            timings["condense"] = round((time.perf_counter() - t) * 1000)

        route = route_question(standalone)
        t = time.perf_counter()
        k_needed = cfg.top_k + (route.extra_k if cfg.router else 0)
        hits = self.retrieve(standalone, group_id, k=max(10, k_needed), route=route)
        timings["retrieval"] = round((time.perf_counter() - t) * 1000)
        context = self.select_context(hits, route)
        top_dense = max((h.dense for h in hits if h.dense is not None), default=0.0)
        res = Result("", timings_ms=timings, standalone_question=standalone, context=context, route=route.kind)
        res.features = {"top_dense": round(top_dense, 4)}

        def finish(answer: str, refused: bool, reason: Optional[str] = None) -> Result:
            res.answer, res.refused, res.refusal_reason = answer, refused, reason
            timings["total"] = round((time.perf_counter() - t_start) * 1000)
            return res

        # relevance gate: nothing in the documents is even close -> refuse without an LLM call
        if not context or (cfg.abstain == "calibrated" and top_dense < cfg.similarity_cutoff):
            return finish(b.NOT_FOUND, True, "gate" if context else "cutoff")

        t = time.perf_counter()
        if cfg.generation == "text":
            answer = self._generate_text(standalone, context)
            timings["generation"] = round((time.perf_counter() - t) * 1000)
            refused = answer.startswith(b.NOT_FOUND)
            res.candidate = "" if refused else answer
            res.sources = [] if refused else [self._source(h) for h in context]
            return finish(answer, refused, "llm" if refused else None)

        data = self._generate_claims(standalone, context)
        timings["generation"] = round((time.perf_counter() - t) * 1000)
        if data.get("answerable") is not True:
            return finish(b.NOT_FOUND, True, "llm")
        claims = []
        raw_claims = data.get("claims")
        for c in raw_claims[:4] if isinstance(raw_claims, list) else []:
            if not isinstance(c, dict) or not isinstance(c.get("text"), str) or not c["text"].strip():
                continue
            try:
                idx = int(str(c.get("block", "")).strip("[] ")) - 1
            except ValueError:
                idx = None
            claims.append(Claim(str(c["text"]).strip(), idx, str(c.get("quote") or ""), str(c.get("calc") or "")))
        texts = [h.text for h in context]
        t = time.perf_counter()
        if cfg.verify:
            verify(claims, texts, standalone)
        else:
            for c in claims:
                c.verified = c.chunk is not None and 0 <= c.chunk < len(context)
        timings["verification"] = round((time.perf_counter() - t) * 1000)

        # second stage: a separate model checks each surviving claim against its passage
        verdicts = {}
        passed_checks = [c for c in claims if c.verified]
        if cfg.critic != "off" and passed_checks:
            t = time.perf_counter()
            # a chunk can end mid-sentence ("... which shall include the extension, if any, granted"
            # | "to the said project ..., the same shall not be charged"): let the critic read on
            neighbours = self._neighbours(group_id) if any(h.seq is not None for h in context) else {}
            critic_texts = [h.text + self._continuation(h, group_id, neighbours=neighbours) for h in context]
            reviews = critic.review(standalone, passed_checks, critic_texts, cfg.critic,
                                    allow_cache=self.cache_documents)
            for i, c in enumerate(passed_checks):
                v = reviews[i] if i < len(reviews) else None
                verdicts[id(c)] = v
                if v is None:
                    c.verified = False
                    c.reason = "critic unavailable: claim could not be checked"
                elif not (v["supported"] and v["relevant"]):
                    c.verified = False
                    c.reason = "critic: " + (v["reason"] or ("not supported by the passage" if not v["supported"]
                                                             else "does not answer the question"))
            timings["critic"] = round((time.perf_counter() - t) * 1000)

        res.claims = [{"text": c.text, "block": None,
                       "context_block": (c.chunk + 1) if c.chunk is not None and 0 <= c.chunk < len(context) else None,
                       "quote": c.quote,
                       "calc": c.calc, "verified": c.verified, "reason": c.reason,
                       "critic": ("unavailable" if verdicts.get(id(c), 0) is None else
                                  "checked" if id(c) in verdicts else "not run")} for c in claims]
        kept = [c for c in claims if c.verified]
        answerable = data.get("answerable") is True
        res.features.update({
            "critic_rejected": sum(c.reason.startswith("critic:") for c in claims),
            "answerable": float(answerable),
            "n_claims": len(claims),
            "n_verified": len(kept),
            "verified_fraction": round(len(kept) / len(claims), 4) if claims else 0.0,
        })
        res.confidence = round(confidence({k: res.features[k] for k in
                                           ("verified_fraction", "top_dense", "n_verified", "answerable")}), 4)
        if not answerable or not claims:
            return finish(b.NOT_FOUND, True, "llm")
        if not kept:
            if any(c.reason.startswith("critic unavailable:") for c in claims):
                return finish(b.NOT_FOUND, True, "critic_unavailable")
            critic_removed = any(c.reason.startswith("critic:") for c in claims)
            return finish(b.NOT_FOUND, True, "critic" if critic_removed else "unverified")

        # render: each kept claim with a citation number pointing into the source list
        order = []
        for c in kept:
            if c.chunk not in order:
                order.append(c.chunk)
        lines = [f"{c.text} [{order.index(c.chunk) + 1}]" for c in kept]
        answer = lines[0] if len(lines) == 1 else "\n".join(f"- {line}" for line in lines)
        res.candidate = answer
        threshold = calibration().get("threshold", cfg.abstain_threshold) if cfg.abstain == "calibrated" else None
        if threshold is not None and res.confidence < threshold:
            return finish(b.NOT_FOUND, True, "low_confidence")
        res.sources = [self._source(context[i]) for i in order]
        for record, claim in zip(res.claims, claims):
            if claim.verified:
                record["block"] = order.index(claim.chunk) + 1
        return finish(answer, False)

    # ---------------------------------------------------------------- generation helpers
    def _generate_text(self, question: str, context: list) -> str:
        blocks = "\n\n".join(f"file_name: {h.file_name}\npage_label: {h.page}\n\n{h.text}" for h in context)
        prompt = self.backend.QA_PROMPT.format(context_str=blocks, query_str=question)
        return llm.complete([{"role": "user", "content": prompt}], self.llm_model, max_tokens=1500,
                            allow_cache=self.cache_documents).text.strip()

    def _generate_claims(self, question: str, context: list) -> dict:
        blocks = "\n\n".join(f"[{i}] ({h.file_name}, page {h.page})\n{h.text}" for i, h in enumerate(context, 1))
        prompt = CLAIMS_PROMPT.format(blocks=blocks, question=question)
        out = llm.complete([{"role": "user", "content": prompt}], self.llm_model, json_mode=True, max_tokens=1800,
                           allow_cache=self.cache_documents)
        return _parse_json(out.text)

    def _source(self, h: Hit):
        return self.backend.Source(file_name=h.file_name, page=h.page,
                                   score=round(float(h.dense if h.dense is not None else h.score), 3), text=h.text,
                                   document_id=h.document_id)
