# SeekAI 🔍

SeekAI is a Retrieval-Augmented Generation (RAG) application for chatting with your documents. Upload PDFs, Word files, slides, spreadsheets and more, then ask questions and get **grounded, cited answers** that come only from your files.

Built with **LlamaIndex, Qdrant, Groq and HuggingFace embeddings**, served by a **FastAPI** REST API with a **React** frontend. A **Streamlit** UI on the same pipeline is kept as a lightweight alternative.

## Features

* **Multi-format, multi-file:** upload `.pdf`, `.txt`, `.docx`, `.csv`, `.md`, `.html`, `.json` and `.pptx` files (up to 20 MB each), several per session.
* **Grounded answers with citations:** each answer shows its source file, page, similarity score and the matching text.
* **Hallucination guardrails:** a similarity cut-off skips the LLM when nothing relevant is retrieved, and a strict prompt makes the model say *"I cannot find the answer in your document"* instead of guessing.
* **Conversational follow-ups:** follow-ups like *"and what about X?"* are rewritten into standalone questions using the last 3 turns before retrieval.
* **Streaming responses:** tokens stream as they are generated, with a per-answer latency breakdown (retrieval, time to first token, total).
* **Multi-tenant isolation:** all users share one Qdrant collection, and every chunk is tagged with a session `group_id`. Each search is filtered on an indexed `group_id`, so a session only ever sees its own documents.
* **Data retention:** a "Clear my documents" button deletes a session's data immediately, and a janitor job removes anything older than 24 hours.
* **Evaluation harness:** `eval.py` measures retrieval hit rate, answer accuracy, out-of-scope refusal and latency percentiles.

## Architecture

```
            ┌──────────── Ingestion ────────────┐
 Upload ─►  SimpleDirectoryReader ─► SentenceSplitter ─► bge-small-en-v1.5 ─► Qdrant
 (≤20 MB)   (PDF/DOCX/PPTX/...)     512 tok / 64 overlap   384-dim vectors     payload: group_id,
                                                                               file_name, uploaded_at
            ┌──────────── Query ────────────────┐
 Question ─► condense with chat history ─► embed ─► top-3 search filtered by group_id
          ─► similarity cut-off (0.4) ─► Groq LLM (strict grounded prompt, streaming)
          ─► answer + citations + latency breakdown
```

| File | Purpose |
|---|---|
| `backend.py` | The RAG pipeline: model/client setup, ingestion, retrieval, generation, cleanup |
| `api.py` | FastAPI REST API over the backend, including an NDJSON streaming endpoint |
| `web/` | React (Vite) frontend: uploads, streamed answers, evidence labels, latency |
| `app.py` | Streamlit UI, a lightweight alternative on the same backend |
| `eval.py`, `eval/` | Evaluation harness, plus a sample document and a labelled question set |

### Key design decisions

* **One shared collection + payload filtering instead of a collection per user.** Thousands of small collections waste memory in Qdrant; a keyword payload index on `group_id` keeps filtered search fast and is Qdrant's recommended multi-tenancy pattern.
* **Chunking: 512 tokens with 64 overlap.** The chunks are big enough to keep a paragraph's context, and small enough that the top 3 fit easily in the prompt. The overlap keeps sentences that fall on a chunk boundary retrievable.
* **Metadata hidden from embeddings.** `group_id` and timestamps are stored for filtering but excluded from the text that is embedded and sent to the LLM, so they don't add noise.
* **Retrieve once, synthesize from those nodes.** The retrieved chunks are reused for generation instead of searching a second time.
* **Shared clients.** The Qdrant client, embedding model and LLM are created once per process, not on every request.

## Setup

Requires **Python 3.12**, **Node 18+** (for the React app) and a free **[Groq API key](https://console.groq.com/keys)**. No vector database server is needed: by default Qdrant runs embedded and stores vectors in `./qdrant_data`.

**1. Install**

```bash
git clone https://github.com/mohan101mk/SeekAI.git
cd SeekAI
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cd web && npm install && cd ..
```

**2. Configure:** copy the template and add your Groq key.

```bash
cp .env.example .env
```

```
groq=your_groq_api_key
QDRANT_MODE=local                # vectors on disk in ./qdrant_data

# Optional: use a Qdrant Cloud cluster instead of local mode
# QDRANT_MODE=cloud
# qdrant_endpoint=https://your-cluster.cloud.qdrant.io
# qdrant_api=your_qdrant_api_key

# Optional tuning
# SIMILARITY_CUTOFF=0.4
# LLM_MODEL=openai/gpt-oss-120b
```

**3. Run:** see [Usage](#usage). The first start downloads the embedding model (`BAAI/bge-small-en-v1.5`, about 130 MB). Later starts load it from the local cache.

> **Local mode** uses Qdrant's embedded engine. It needs no server or account, but only one process can open `./qdrant_data` at a time, so run the API *or* Streamlit, not both. Search compares every stored vector, which is fast for demo-sized data. For production, point it at Qdrant Cloud, or self-host Qdrant with `docker run -p 6333:6333 qdrant/qdrant` and set `qdrant_endpoint=http://localhost:6333`.

## Usage

**React app (recommended).** It needs two terminals and Node 18+.

```bash
uvicorn api:app --port 8000          # terminal 1: the API (docs at http://localhost:8000/docs)
```
```bash
cd web && npm install && npm run dev # terminal 2: the UI at http://localhost:5173
```

Vite proxies `/api/*` to the FastAPI server, so the browser talks to one origin. The app offers a bundled sample handbook (`web/public/sample/`) with suggested questions: a fact lookup, a follow-up that relies on chat history, and an out-of-scope question that should be declined.

What the UI shows:
* **Documents rail:** each file's bar is proportional to its chunk count, with pages, chunks and indexing time.
* **Streamed answers:** when a follow-up was rewritten, the standalone query is shown as "Searched as …".
* **Evidence labels:** ranked chunks with file, page, similarity score and excerpt. The sentence that best matches the question and answer is highlighted (a word-overlap match computed in the browser). Clicking a label expands the full chunk and dims the others.
* **Timing line:** rewrite, retrieval, first-token and total latency for every answer, and whether the LLM was called at all.

**Streamlit UI (alternative)**
```bash
streamlit run app.py
```

> If your virtual environment was moved after it was created, call the tools through Python: `venv/bin/python -m uvicorn ...`, `venv/bin/python -m streamlit ...`.

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/sessions` | Create a session ID |
| `POST` | `/sessions/{id}/documents` | Upload a file (multipart) and get ingestion stats back |
| `GET` | `/sessions/{id}/documents` | List the session's files |
| `POST` | `/sessions/{id}/query` | `{"question": "...", "history": [...]}` → answer, sources, timings |
| `POST` | `/sessions/{id}/query/stream` | Same input, streamed as NDJSON: `meta` (sources, rewrite, retrieval timing), `token`…, `done` (final timings) |
| `DELETE` | `/sessions/{id}` | Delete all of the session's data |

**Evaluation**
```bash
python eval.py                                  # bundled sample handbook
python eval.py --file my.pdf --questions my.json --out results.json
```

The question file is a JSON list of cases: `{"question", "expected_context", "expected_keywords"}` for answerable questions, `{"question", "should_refuse": true}` for out-of-scope ones, and an optional `history` for follow-up questions.

Sample run (bundled handbook, 15 questions, local Qdrant, Groq `gpt-oss-120b`):

| Metric | Result |
|---|---|
| Retrieval hit rate @3 | 12/12 (100%) |
| Answer accuracy | 12/12 (100%) |
| Out-of-scope refusal | 3/3 (100%) |
| Retrieval latency (p50) | ~50 ms |
| End-to-end latency (p50) | ~0.7 s |

The bundled document is small (2 chunks), so this is a sanity check of the pipeline, not a benchmark. Run `eval.py` on your own documents and questions for meaningful numbers.

## Limitations and roadmap

* No OCR yet: scanned PDFs and images are rejected with a clear message. Next step: Tesseract or a vision model for OCR.
* Dense-only retrieval. Hybrid search (BM25 + dense) and a cross-encoder reranker would help with exact-term queries.
* The evaluation uses keyword matching. LLM-as-judge faithfulness scoring (e.g. RAGAS) would be a stronger signal.
