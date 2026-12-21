# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

React (Vite) single-page frontend in `web/`, calling the FastAPI service (`api.py`) over HTTP. Python backend: LlamaIndex, Qdrant (cloud or embedded local mode), Groq LLM, bge-small-en-v1.5 embeddings.

## Users

Two audiences use the same screen:
- **People chatting with their own documents:** they upload a handbook, paper or policy and want quick, trustworthy answers they can verify.
- **Technical viewers** (interviewers, engineers) watching a live demo, who want to see *how* the answer was produced: which chunks were retrieved, how similar they were, how the question was rewritten, and how long each stage took.

The pipeline detail is shown on demand. The answer leads, and the internals are one interaction away.

## Product Purpose

SeekAI is a Retrieval-Augmented Generation app. Users upload documents (PDF, DOCX, PPTX, CSV, MD, HTML, JSON, TXT, up to 20 MB each), ask questions in natural language, and get answers grounded only in those documents, with citations to the file and page. Success means the user trusts the answer because they can see where it came from, and the app clearly says "I cannot find the answer in your document" instead of guessing.

## Positioning

Grounded and transparent rather than conversational. Every answer carries its evidence (source passages with similarity scores) and its cost (retrieval and generation latency). The app declines out-of-scope questions without calling the LLM when nothing relevant is retrieved. Each session's documents are isolated and temporary (deleted after 24 hours, or immediately on request).

## Operating Context

- Live demos over screen share on a laptop, in a technical interview setting.
- Typical flow: upload the bundled sample (`eval/sample_doc.md`, a fictional "Northwind Robotics" handbook), ask factual questions, ask a follow-up that depends on the previous turn, ask an out-of-scope question to show refusal, then upload the user's own real PDFs.
- Sessions are anonymous; the session ID is the tenant key.

## Capabilities and Constraints

- API: create session, upload document (returns its unique ID, pages, chunks, parse/embed timings), list documents, query (answer, standalone question, claim citations, sources with document ID/file/page/score/text, timings in ms), streaming query, delete session.
- Default v2 retrieval combines dense embeddings and BM25. The router selects 4–7 context chunks, section chunks use up to 350 tokens, and the configurable similarity cut-off defaults to 0.4. The legacy option uses dense top-3 retrieval and 512-token chunks with 64-token overlap.
- Follow-up questions are rewritten into standalone questions using the last 3 turns.
- Optional RapidOCR extracts text from image-only PDFs. Files with no extractable content receive an upload error.
- Local API access is enabled by default; remote deployments require an API key. Session UUIDs isolate documents. Chat history is cached in the browser for the active session.
- Local Qdrant mode supports a single API worker per storage directory.
- The configured vector store must be reachable; storage errors surface explicitly. The server does not switch to a different database.

## Brand Commitments

- Name: **SeekAI**.
- No other binding identity assets exist.

## Evidence on Hand

- Measured on the bundled sample, 15 questions: retrieval hit rate 12/12, answer accuracy 12/12, out-of-scope refusal 3/3, retrieval p50 ≈ 33–52 ms, end-to-end p50 ≈ 0.4–0.7 s. The sample is small (2 chunks), so these figures are a sanity check, not a benchmark, and must not be presented as benchmark claims in the UI.
- There are no users, testimonials or customers. Never invent them.

## Product Principles

1. **The answer leads; the evidence is one step away.** Never bury the answer under internals, and never hide where it came from.
2. **Honest refusal is a feature.** "Not in your documents" is a first-class, clearly designed state, not an error.
3. **Show the real pipeline.** Scores, rewrites and timings come from the backend; nothing in the UI is decorative or simulated.
4. **Calm under demo pressure.** Every state (empty, uploading, indexing, streaming, error, refusal) is legible at a glance on a shared screen.

## Accessibility & Inclusion

No product-specific requirement established beyond WCAG AA contrast and full keyboard operation.
