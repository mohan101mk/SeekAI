# SeekAI

**Ask questions about your documents. Get answers you can verify.**

SeekAI is a document question-answering application built with Retrieval-Augmented Generation (RAG). Upload files, ask questions in natural language, and inspect the passages behind each answer. It verifies individual claims and declines questions when the evidence is insufficient.

| **175** golden questions | **94.0%** evidence recall in context | **96.0%** evidence recall@10 |
| :---: | :---: | :---: |
| RERA evaluation set | Current v2 retrieval | Current v2 retrieval |

[Quick start](#quick-start) · [Architecture](#architecture) · [Evaluation](#evaluation) · [API](#api) · [Development](#development)

## Features

- **Document intelligence** — layout-aware PDF parsing, conditional OCR and section-aware chunking. Supports PDF, DOCX, PPTX, TXT, MD, CSV, HTML and JSON.
- **Hybrid retrieval** — semantic search and BM25 keyword search, combined using Reciprocal Rank Fusion (RRF).
- **Verified answers** — claim-level quotes, numeric checks, a semantic critic and confidence-based refusal.
- **Conversational chat** — follow-up questions, clickable citations, claim checks and latency breakdowns.
- **Session isolation** — scoped document retrieval, immediate clearing and automatic expiry after 24 hours.
- **Evaluation dashboard** — reports, failure tracing, ablations and retrieval regression checks.

## Quick start

**Requirements:** Python 3.12, Node.js 18+ and a [Groq API key](https://console.groq.com/keys).

### 1. Install dependencies

```bash
git clone https://github.com/mohan101mk/SeekAI.git
cd SeekAI
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-ocr.txt  # Optional OCR support
npm ci --prefix web
```

### 2. Configure

```bash
cp .env.example .env
```

Set your Groq key in `.env`:

```dotenv
groq=your_groq_api_key
QDRANT_MODE=local
```

Embedded Qdrant stores data in `./qdrant_data`. The embedding model (about 130 MB) is downloaded on first use and cached locally.

### 3. Start both services

**Terminal 1 — FastAPI** (from the project root)

```bash
venv/bin/python -m uvicorn api:app --port 8000
```

**Terminal 2 — React** (from the project root)

```bash
cd web
npm run dev
```

| Service | URL |
| --- | --- |
| SeekAI chat | [localhost:5173](http://localhost:5173) |
| Evaluation dashboard | [localhost:5173/#/evals](http://localhost:5173/#/evals) |
| API documentation | [localhost:8000/docs](http://localhost:8000/docs) |
| Health check | [localhost:8000/health](http://localhost:8000/health) |

Try the bundled sample handbook, then ask a follow-up question or something outside the document to see how refusal works.

## Architecture

```mermaid
flowchart LR
    UI["React · Vite"] <-->|"HTTP / NDJSON"| API["FastAPI"]
    API --> P["SeekAI v2 pipeline"]
    P --> E["Local BGE embeddings"]
    P <-->|"Vectors + metadata"| DB[(Qdrant)]
    P <-->|"Generate + critique"| G["Groq API"]
```

| Layer | Technology | Responsibility |
| --- | --- | --- |
| Frontend | React, Vite | Upload, chat, evidence and reports |
| API | FastAPI | Sessions, validation, streaming and access controls |
| Document processing | pdfplumber, RapidOCR, LlamaIndex readers | Text, tables, sections and page provenance |
| Retrieval | BGE-small, Qdrant, BM25 | Dense and lexical search |
| Generation | Groq GPT-OSS 120B | Structured claims with evidence quotes |
| Verification | Python, GPT-OSS Safeguard 20B | Quote, number and semantic checks |

### Document ingestion

```mermaid
flowchart LR
    A["Upload file"] --> B["Parse layout"]
    B --> C{Usable text?}
    C -->|Yes| D["Section chunks"]
    C -->|No · PDF| O["OCR fallback"] --> D
    D --> E["384-d embeddings"] --> F[(Qdrant)]
```

Chunks preserve document headings and section boundaries with a 350-token cap. Each stored point carries its text, vector, session ID, unique upload ID, source page, section and upload timestamp. The parser retains table structure where possible.

### Question answering

```mermaid
flowchart TD
    Q["User question"] --> W["Rewrite follow-up if needed"]
    W --> R["Question router"]
    R --> D["Dense search"]
    R --> B["BM25 search"]
    D --> F["Rank fusion · 4–7 context chunks"]
    B --> F
    F --> G{Relevant evidence?}
    G -->|Yes| L["Generate claims + quotes"]
    G -->|No| N["Decline"]
    L --> V["Verify quotes and numbers"]
    V --> C["Semantic critic"]
    C --> S{Sufficient confidence?}
    S -->|Yes| A["Verified answer + citations"]
    S -->|No| N
```

1. A rule-based router adjusts the context size and lexical weight for narrative, numeric, table and multi-part questions.
2. Dense and BM25 retrieval search active documents in the current session. RRF combines their ranks.
3. A relevance gate skips generation when retrieval is too weak. The generator returns JSON claims with a cited block, quote and optional calculation.
4. Python checks the quote and numbers against the source. A separate critic checks whether each retained claim is supported and relevant. Missing critic verdicts cause the affected claims to be withheld.
5. A confidence gate decides whether to answer. The API delivers the verified text with numbered citations, or a refusal reason.

For example, if a source says *“Up to 10 unused days can be carried forward”*, a claim of 20 days fails numeric verification. A real quote used in the wrong context can still fail the semantic critic.

### Defaults

| Parameter | Value |
| --- | --- |
| Section chunk cap / overlap | 350 tokens / up to 2 lines |
| Embedding model | `BAAI/bge-small-en-v1.5` (384 dimensions, local CPU) |
| Retrieval candidates / selected context | 20 per search / 4–7 chunks |
| Relevance / confidence gates | 0.4 / 0.5 |
| Conversation history | Last 3 Q/A pairs |
| File and session limits | 20 MB/file · 20 files · 100 MB · 2,500 chunks/session |
| Retention | 24 hours, with a cleanup worker every minute |

See [pipeline configuration](seekai/config.py) for available presets and [environment template](.env.example) for model and storage settings. The original dense-only pipeline is available via `SEEKAI_PIPELINE=legacy`.

## Evaluation

The [RERA golden set](eval/golden/rera_v1.json) contains **175 questions** over two public real-estate documents, a scanned gazette copy of the RERA Act and Bihar's proforma sale agreement. It covers facts, figures, tables, multi-hop questions, follow-ups and 26 questions that should be refused or corrected.

### Retrieval results

All three runs use the same 149 answerable questions from the full set. Retrieval-only evaluation requires no LLM calls.

| Metric | Legacy v1 | Previous v2 | Current v2 |
| --- | ---: | ---: | ---: |
| Evidence recall in model context | 36.2% | 95.3% | **94.0%** |
| Evidence recall@10 | 45.0% | 96.0% | **96.0%** |
| MRR@10 | 0.314 | 0.789 | **0.800** |

The current run passes the retrieval regression gate. The historical [ablation study](eval/reports/ablations.md) shows that layout-aware parsing, hybrid search and section-aware chunks contribute most to the improvement.

### End-to-end results

The current GPT-OSS 120B run uses a reference-based GPT-OSS 20B judge to score answers against golden answers and evidence. It paused after 100 questions when the provider quota was reached.

| Metric | Current partial run |
| --- | ---: |
| Progress | 100 / 175 |
| Answer accuracy | 84.0% |
| Selective accuracy (correct when answered) | 90.3% |
| Coverage (answered) | 93.0% |
| False-refusal rate | 7.0% |
| Retrieval p50 | 51.5 ms |
| End-to-end p50 (includes quota waits) | 21.14 s |

All 100 completed cases are answerable; full-set accuracy and unanswerable-case refusal metrics are pending. Earlier runs used keyword and number scoring, so comparisons across judge methods require care.

**Reports:** [Current retrieval](eval/reports/rera_v1-v2-retrieval-current.md) · [Partial end-to-end](eval/reports/rera_v1-full-v2-120b-reference-judge.md) · [Resume status](eval/reports/rera_v1-full-v2-120b-reference-judge-resume.md) · [Historical core results](eval/reports/rera_v1-core-v2-20b.md) · [Historical held-out results](eval/reports/rera_v1-holdout-v2-qwen.md) · [All reports](eval/reports/)

### Reproduce

Run from the project root with the virtual environment activated. Evaluation uses a separate local Qdrant store.

```bash
# Verify the corpus and golden evidence
python eval/fetch_corpus.py eval/corpus/rera.manifest.json
python eval/verify_golden.py eval/golden/rera_v1.json

# Full retrieval benchmark (no Groq calls)
python eval.py --golden eval/golden/rera_v1.json --retrieval-only --label v2-retrieval-local

# Smaller end-to-end runs (requires Groq)
python eval.py --golden eval/golden/rera_v1.json --core --label v2-core-local
python eval.py --golden eval/golden/rera_v1.json --holdout 30 --label v2-holdout-local
```

Use `--pipeline legacy` for baseline runs, `--set FIELD=VALUE` for ablations, and `--judge-model` to configure the reference judge. Reports include per-question failure tracing, confidence intervals and stage timings. Evaluation-only caching allows identical model requests to be replayed.

## API

Interactive request schemas are available at `/docs`.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | Storage readiness and active pipeline |
| POST | `/sessions` | Create a session |
| POST / GET | `/sessions/{id}/documents` | Upload or list documents |
| POST | `/sessions/{id}/query` | Answer, citations, claims and timings |
| POST | `/sessions/{id}/query/stream` | NDJSON stream: meta → verified text → done |
| DELETE | `/sessions/{id}` | Clear session data |
| GET | `/evals`, `/evals/{name}` | Evaluation reports |

### Deployment and access

- Local Qdrant mode requires one API process. For multiple workers, configure Qdrant Cloud or a Qdrant server using `.env.example`. Storage failures return HTTP 503.
- Remote API access requires `SEEKAI_API_KEY` (sent in `X-API-Key`) and configured frontend origins via `SEEKAI_ALLOWED_ORIGINS`. For a public frontend, use an authenticated HTTPS reverse proxy that supplies the key server-side. Keep session UUIDs private.
- Upload and query requests are bounded by size, rate and concurrency limits. HTTP 429 includes a `Retry-After` header.

## Development

| Path | Purpose |
| --- | --- |
| [`api.py`](api.py) | FastAPI endpoints and lifecycle |
| [`backend.py`](backend.py) | Shared models, Qdrant storage and session operations |
| [`seekai/`](seekai/) | Parsing, chunking, retrieval, routing, verification and generation |
| [`web/`](web/) | React frontend and evaluation dashboard |
| [`eval.py`](eval.py), [`eval/`](eval/) | Evaluation harness, golden data, reports and regression gate |
| [`tests/`](tests/) | Python tests |

```bash
pip install -r requirements-dev.txt
python -m pip check
python -m pytest -q tests
npm test --prefix web
npm run build --prefix web
```

The [CI workflow](.github/workflows/eval.yml) runs backend and frontend tests, validates the golden set and checks retrieval against the [regression thresholds](eval/gate.json) without a Groq API key.

## Limitations

| Area | Current limitation |
| --- | --- |
| Evaluation | A single legal domain and one annotator. Current end-to-end results are partial. |
| OCR | Complex tables and poor-quality scans can lose evidence. |
| Verification | A semantic critic can misjudge a claim and adds inference latency. |
| Confidence | Default heuristic weights need calibration on independent data. |
| Scale | Embedded storage supports one process, and inference is subject to provider quotas. |

Further reading: [Design notes](DESIGN.md) · [Product overview](PRODUCT.md)
