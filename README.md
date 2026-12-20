# SeekAI 🔍

SeekAI is a Retrieval-Augmented Generation (RAG) application for chatting with your documents. Upload PDFs, Word files, slides, spreadsheets and more, then ask questions and get **grounded, cited answers** that come only from your files.

Built with **LlamaIndex, Qdrant, Groq and HuggingFace embeddings**, served by a **FastAPI** REST API with a **React** frontend. A **Streamlit** UI on the same pipeline is kept as a lightweight alternative.

## What's new in v2: answers you can check

v1 answered from retrieved chunks and trusted the model to stay grounded. v2 is built around one question: **can a reader verify every sentence, and does SeekAI know when it can't answer?** On a 175-question golden set over a scanned statute and a sale agreement, v2 gets the evidence in front of the model 95% of the time (v1: 36%). On a fresh held-out sample it answers 85% of answerable questions correctly, against v1's 56%, while staying as precise when it does answer (see [Evaluation](#evaluation)). What changed:

* **Layout-aware parsing.** pdfplumber word positions rebuild lines, statute margin notes are split from the body text, running heads are dropped, tables become Markdown, and pages without a usable text layer fall back to OCR (RapidOCR). On the scanned Act, v1's parser glued every word together ("Providedthatdifferentdates"), so 81 of 149 evidence quotes never reached the index.
* **Section-aware chunks.** Chunks follow the document's own structure (chapters, numbered sections, schedules) and carry a `[Document | Section]` header, so a chunk about "refund within 45 days" knows it belongs to *Section 18, Return of amount*.
* **Hybrid retrieval.** Dense (bge-small) and BM25 rankings are fused with reciprocal-rank fusion, so exact terms, section numbers and figures are found even when the embedding misses them.
* **Question router.** Numeric, table and multi-part questions get a larger context and more lexical weight. (Honest note: on this set the router adds under one point; the parser, BM25 and chunking do the work.)
* **Claim-level verification.** The model must answer as JSON claims, each with a cited block and a verbatim quote. Each quote is checked against the cited text, and every number in a claim must appear in the source or follow from shown arithmetic on quoted numbers (`15+15+15+15=60`). Unsupported claims are dropped before the answer is shown.
* **A second-model critic.** Deterministic checks prove that a quote exists. They can't tell when a real quote is used for the wrong situation, like a definition of "person" cited for "family", or a general tax clause cited where the next proviso says the opposite. Each surviving claim goes to a separate model (`gpt-oss-safeguard-20b`, built for classifying against a written policy) with the cited passage. When a chunk ends mid-sentence, the critic also reads on into the next chunk. Claims it judges unsupported or off-question are removed.
* **Calibrated abstention.** A small logistic model turns verification and retrieval signals into a confidence score. Below the threshold SeekAI declines instead of guessing. The threshold is fitted with leave-one-out cross-validation on the eval set, and the risk–coverage curve shows the trade-off.
* **Evaluation as a product feature.** There is a golden set with machine-verified evidence, per-question failure tracing (parse → chunk → retrieve → rank → generate), ablations, robustness tests, a CI regression gate, and an evaluation dashboard in the React app (`#/evals`).

Everything from v1 is still here: multi-format uploads, streamed cited answers, conversational follow-ups, session isolation in one Qdrant collection, 24-hour retention, and the legacy pipeline itself (`SEEKAI_PIPELINE=legacy`).

## Architecture

```
            ┌──────────────────────────── Ingestion ─────────────────────────────┐
 Upload ─► parse (pdfplumber words → lines, margin notes, tables; OCR fallback)
        ─► section chunker (~350 tokens, never crosses a section, header per chunk)
        ─► bge-small-en-v1.5 ─► Qdrant (payload: group_id, file, page, section, kind)

            ┌──────────────────────────── Query ─────────────────────────────────┐
 Question ─► condense with chat history ─► router (narrative / numeric / table / multi)
          ─► dense top-k ⊕ BM25 top-k ─► reciprocal-rank fusion ─► context (4–7 blocks)
          ─► relevance gate (skip the LLM if nothing is close)
          ─► Groq LLM → JSON claims {text, block, quote, calc}
          ─► verify each claim (quote in block, numbers supported) ─► drop the rest
          ─► critic model: does the passage say this, about the thing asked? ─► drop the rest
          ─► calibrated confidence ─► answer with [n] citations, or decline
```

| File | Purpose |
|---|---|
| `seekai/` | The v2 pipeline: `parsing`, `chunking`, `router`, `pipeline` (retrieval, generation, abstention), `verification`, `critic`, `matching`, `llm` (Groq client with disk cache), `config` (presets and ablation switches) |
| `backend.py` | Shared setup (Qdrant, embeddings, prompts), the legacy pipeline, and the `answer_question` / `upsert_documents` entry points the UIs call |
| `api.py` | FastAPI REST API, NDJSON streaming, read-only `/evals` endpoints for the dashboard |
| `web/` | React (Vite) frontend: chat with evidence labels and claim checks (`#/`), evaluation dashboard (`#/evals`) |
| `app.py` | Streamlit UI, a lightweight alternative on the same backend |
| `eval.py`, `eval/` | Evaluation harness, golden sets, corpus manifest and fetcher, golden-set linter, ablation runner, CI gate |
| `tests/` | Unit tests for matching, verification, routing and chunking |

### Key design decisions

* **Deterministic checks first, a model second.** Checking a quote against its source and a number against the quote is string matching and arithmetic. It is cheap and reproducible, and it can't hallucinate. Only claims that pass go to the critic model, which can only remove claims, never add or rewrite them. If the critic is unavailable, the answer goes out with the deterministic checks alone. The fuzzy matcher tolerates OCR slips ("prevrous", "ofthe") but never fuzzes digits, ordinals or negations, so "first slab" never matches "third slab".
* **Abstention is a calibrated decision, not a prompt instruction.** v1 relied on the model saying "I cannot find the answer". v2 still lets it, but also declines when the evidence is weak, and the threshold comes from data (it maximises right answers minus twice the wrong ones, because a wrong answer costs more than a refusal).
* **One shared collection + payload filtering instead of a collection per user.** Thousands of small collections waste memory in Qdrant, while a keyword payload index on `group_id` keeps filtered search fast. This is Qdrant's recommended multi-tenancy pattern.
* **BM25 is computed per session at query time.** A session holds a handful of documents, so scoring its chunks in memory takes milliseconds and needs no second index to keep in sync.
* **Metadata is hidden from embeddings.** `group_id`, timestamps, page and section are stored for filtering and citations, but excluded from the embedded text.
* **Shared clients.** The Qdrant client, embedding model and pipeline are created once per process.

## Setup

Requires **Python 3.12**, **Node 18+** (for the React app) and a free **[Groq API key](https://console.groq.com/keys)**. No vector database server is needed: by default Qdrant runs embedded and stores vectors in `./qdrant_data`.

**1. Install**

```bash
git clone https://github.com/mohan101mk/SeekAI.git
cd SeekAI
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-ocr.txt   # optional: OCR for image-only scans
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
# SEEKAI_PIPELINE=v2               # or "legacy" for the original v1 pipeline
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
* **Claim check (v2):** under each answer, how many claims matched a quote in the source, the calibrated confidence, and any claims that were removed and why. Refusals say which safeguard fired (nothing relevant retrieved, model found no answer, claims failed verification, or low confidence).
* **Evidence labels:** the cited chunks with file, page, section, similarity score and excerpt. The sentence that best matches the question and answer is highlighted (a word-overlap match computed in the browser). Clicking a label expands the full chunk and dims the others.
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
| `GET` | `/health` | Status and the active pipeline (`v2` or `legacy`, retrieval mode, top-k) |
| `GET` | `/evals`, `/evals/{name}` | Evaluation report summaries / one full report (feeds the dashboard) |

v2 query responses also carry `claims` (text, cited block, quote, `verified`, reason), `confidence`, `route`, `refusal_reason` and the calibrated `threshold`.

## Evaluation

The v1 eval asked 15 questions about a 2-chunk handbook and scored 100%, which proved nothing. v2 ships an evaluation built to find failures, and to say *where* in the pipeline each one happened.

### The golden set

[`eval/golden/rera_v1.json`](eval/golden/rera_v1.json) has **175 questions** over two public documents of different difficulty:

| Document | Pages | Why it's hard |
|---|---|---|
| Real Estate (Regulation and Development) Act, 2016, scanned gazette copy | 39 | A phone-scanner OCR text layer with glued words, OCR slips ("thiity", "prevrous") and margin notes spliced into lines |
| Bihar RERA proforma agreement for sale | 24 | Long contract clauses, a payment-plan schedule, blank price tables, typos in the original ("forth-five days") |

| Category | n | What it tests |
|---|---|---|
| fact | 76 | single-passage lookups |
| numeric | 41 | figures, days, percentages, penalties (checked with tolerances, and word numbers are parsed) |
| table | 17 | schedules and the payment plan |
| multi_hop | 9 | combining the agreement and the Act |
| follow_up | 6 | questions that only make sense with chat history |
| unanswerable_near_miss | 12 | plausible questions the documents don't answer (stamp duty, the project's RERA number) |
| unanswerable_offtopic | 6 | nothing to do with the documents |
| false_premise | 8 | questions that assume something the documents contradict ("Why does the Act allow a 25% advance?") |

Every answerable question carries a verbatim evidence quote. [`eval/verify_golden.py`](eval/verify_golden.py) checks each quote against the PDF and records its page, and CI runs it, so the golden set can't silently drift from the corpus. 40 questions are marked `core` for end-to-end runs, because Groq's free tier allows 100 LLM calls per model per day. The PDFs are committed under `eval/corpus/files/`: [`eval/fetch_corpus.py`](eval/fetch_corpus.py) verifies their SHA-256 hashes (and re-downloads any that are missing).

### Failure tracing

For every question, `eval.py` follows the evidence quote through the pipeline and records the first stage that lost it:

`parse_loss` (not in the parsed text) → `chunk_split` (split across chunks) → `retrieval_miss` (not in the top 10) → `ranking_miss` / `cutoff_drop` (retrieved but not shown to the model) → `false_refusal` / `generation_error` (shown, but the answer was refused or wrong) → `abstention_failure` (should have declined, didn't).

Numbers come with 95% bootstrap intervals. Answer correctness is checked deterministically (required terms and numbers with tolerances), not by an LLM judge.

### Results

**Retrieval** (all 149 answerable questions, no LLM calls):

| | legacy (v1) | v2 |
|---|---|---|
| Evidence reached the model | 36.2% [28–44] | **95.3%** [92–99] |
| Evidence in top 10 | 45.0% [37–53] | **96.0%** [93–99] |
| MRR@10 | 31.4% [25–38] | **78.9%** [74–84] |
| Evidence lost in parsing | 81 | **0** |

**End to end** (40 core questions, both pipelines on Groq `gpt-oss-20b`):

| | legacy (v1) | v2 |
|---|---|---|
| Correct answers (30 answerable) | 43.3% [27–60] | **83.3%** [70–97] |
| Right when it answered | 77.8% [57–95] | **92.9%** [82–100] |
| Questions answered | 45.0% | 70.0% |
| Refused though the evidence was shown | 46.7% | **10.0%** |
| Declined or corrected the 10 trap questions | 90.0% | **100%** |

**Held-out checks.** The core set was used to find and fix errors, so it flatters v2. Two held-out samples measure it honestly. Each has 30 questions sampled by category from questions never inspected while building v2, and the second excludes the first.

*Sample 1* (both pipelines on `gpt-oss-120b`, run before the critic and the last verifier fixes):

| | legacy (v1) | v2 |
|---|---|---|
| Evidence reached the model | 38.5% [19–58] | **88.5%** [73–100] |
| Correct answers (26 answerable) | 61.5% [42–81] | **69.2%** [50–85] |
| Right when it answered | **100%** | 81.8% [64–96] |
| Questions answered | 53.3% | 73.3% |
| Refused though the evidence was shown | 38.5% | 19.2% |

This sample was humbling. Retrieval was clearly better, but end to end the intervals overlapped, and the stronger model made legacy so cautious that it was never wrong when it answered. Error analysis of v2's nine misses drove the next round of work:
* Three correct claims on the scanned Act were rejected by the verifier, because the model elided a quote with "…" or copied OCR-glued words like "ofsixty days". The verifier now handles both, and re-anchors a claim to the source sentence when the model's quote is unusable.
* One answer was verified but wrong: a definition of "person" cited for "family". That led to the critic.

*Sample 2* (fresh, both pipelines on `qwen3.8-27b`, a model family not used anywhere during development; v2 with all fixes and the critic):

| | legacy (v1) | v2 |
|---|---|---|
| Evidence reached the model | 44.4% [26–63] | **100%** |
| Correct answers (27 answerable) | 55.6% [37–74] | **85.2%** [70–96] |
| Right when it answered | **93.8%** [79–100] | 92.0% [80–100] |
| Questions answered | 53.3% | **83.3%** |
| Refused though the evidence was shown | 40.7% | **7.4%** |
| Declined or corrected the 3 trap questions | 100% | 100% |

Paired on the same 27 answerable questions, v2 gets 29.6 points more right (bootstrap 95% CI 7–52): 10 questions only v2 got right, 2 only legacy did. v2 answers far more often at about the same precision. Its four misses:
* one scoring artefact: "the allottee is prohibited from removing any wall" fails a check for "not" or "no";
* one incomplete answer, which left out the two-thirds consent;
* two correct answers withheld. In one, the scan reads "thiity days". In the other, Qwen's quote itself was garbled ("12ectify").

The critic made one wrong removal: on the scan's "ofsixty- five years" it read the age limit as sixty. Both OCR problems now have general fixes with unit tests: number words with a single OCR-confusable letter, and normalised text for the critic. Because they were found on this sample, the replay with them (88.9% correct, 92.3% right when answered) is post-hoc, not a held-out result. The same replay lifts sample 1 to 84.6% correct and 88.0% right when answered.

**What each part buys.** Retrieval-only ablations, each switching off one v2 feature ([full table](eval/reports/ablations.md)):

| Run | Evidence reached the model |
|---|---|
| v2 | **95.3%** |
| without the layout-aware parser | 44.3% |
| without BM25 fusion (dense only) | 81.9% |
| with 512-token windows instead of section chunks | 86.6% |
| with the legacy context size (top 3) | 89.9% |
| without the question router | 94.6% |
| forcing RapidOCR instead of the scan's text layer | 45.6% |
| robustness: 3% / 8% simulated OCR noise | 87.2% / 63.1% |
| robustness: 27 core questions reworded by a home buyer | 85.2% (legacy 37.0%) |

The parser does most of the work. On the scan, v1's pypdf extraction lost the spaces between words, so 81 evidence quotes simply weren't in the index. BM25 fusion and section chunks each add a clear margin. The router barely matters here, and forcing OCR makes things *worse*: the scan's own text layer beats a fresh RapidOCR pass.

**Verification, the critic and abstention, honestly.** The same model outputs were replayed from cache with each check switched off (`--set verify=false`, `--set critic=off`, `--set abstain=none`):

* **The critic** caught two wrong answers that every deterministic check passed. In fp-001, a false-premise question about tax increases was "confirmed" with a real clause, while the next proviso says the opposite. In act-007, a definition of "person" was cited for "family". It also wrongly removed one correct answer (act-061, "a penalty of up to ten per cent"), because the passage allows a further 10% for continued violations. That is a completeness judgment, which isn't the critic's job. Net effect: core goes from 86.7% correct and 90.0% right when answered to 83.3% and 92.9%, and the trap questions from 9/10 to 10/10. Held-out sample 1 goes from 84.6% to 88.0% right when answered at no cost, and sample 2 is unchanged. It's a modest trade on small samples, and the policy fix for act-061 is on the roadmap.
* **Claim verification** changes no outcome on core with the current verifier. The one answer it withheld in earlier runs turned out to be a true claim it couldn't read (the scan says "thiity days"), on an answer that was incomplete anyway. None of the models here invented quotes or figures on these questions, so the deterministic checks act as a floor: they guarantee that every shown claim has a real quote and real numbers, and they decide which claims the critic sees. What they can't catch are real quotes used for the wrong situation, which is the critic's job.
* **Getting the verifier this far took error analysis.** It used to reject correct claims that quoted a typo'd number word ("forth-five days"), OCR-garbled or glued text ("ofsixty", "thiity"), or an elided quote ("…"), or whose quote the model had stitched together. Each fix is a general rule with unit tests, and none fuzzes digits, ordinals or negations. Before the first fixes, core was at 80.0% correct.
* **The calibrated confidence threshold changes nothing.** A logistic refit (`--calibrate`) couldn't separate right from wrong answers out of sample, so it was rejected rather than shipped.

**Latency.** Retrieval takes about 55 ms p50 for both pipelines. On the free tier, end-to-end latency is dominated by Groq's tokens-per-minute throttling during batch evals (legacy 8.9 s, v2 13.3 s p50). Interactively, a v2 answer on the sample handbook takes under 1 s before the critic. The critic adds one call of about 0.3–0.5 s, but its 2,000 tokens-per-minute free-tier limit made nearly every critic call in the batch evals wait 20 s or more.

### Running it

```bash
python eval/fetch_corpus.py eval/corpus/rera.manifest.json       # verify (or download) and checksum the PDFs
python eval/verify_golden.py eval/golden/rera_v1.json             # every evidence quote is in the corpus
python eval.py --golden eval/golden/rera_v1.json --retrieval-only # retrieval metrics, no LLM, about 1 minute
python eval.py --golden eval/golden/rera_v1.json --core           # end to end on the 40 core questions
python eval.py --golden eval/golden/rera_v1.json --holdout 30     # end to end on a held-out sample
python eval.py ... --pipeline legacy                              # the v1 pipeline, for comparison
python eval.py ... --set chunker=sentence --set retrieval=dense   # any config field, for ablations
python eval/ablations.py                                          # the full retrieval ablation grid
```

Reports go to `eval/reports/` as Markdown and JSON. The React app's **Evaluation** page (`#/evals`) charts them. LLM responses are cached on disk during evals (`.cache/llm/`), so reruns and post-processing ablations are free.

**CI gate.** [`.github/workflows/eval.yml`](.github/workflows/eval.yml) runs the unit tests, lints the golden set, runs the retrieval eval on all 175 questions and fails the build if it drops below the floors in [`eval/gate.json`](eval/gate.json). It needs no API key, because retrieval-only runs make no LLM calls.

## Limitations and roadmap

* **One domain, one annotator.** The golden set covers Indian real-estate law and contracts. The questions were written by one person (with AI help) and the evidence was machine-checked, but answers were not double-annotated. Treat the numbers as a careful case study, not a benchmark.
* **Small end-to-end samples.** Groq's free tier allows 100 requests per model per day, so the end-to-end runs use a 40-question core subset plus two 30-question held-out samples, and their intervals are wide (±10–15 points). Retrieval metrics use all 175 questions and need no LLM.
* **OCR is a fallback, not a strength.** On this scan, re-OCRing with RapidOCR is far worse than the existing text layer (45.6% vs 95.3% evidence recall), because it glues words together. A vision-language OCR would be the next step for image-only scans.
* **The critic is a model, so it can be wrong.** It removed one correct answer on core because the passage said more than the claim. A policy line saying that "the passage says more" is not a reason to reject is the next step, but it needs a fresh critic run to measure. It catches a real quote used for the wrong situation, which string matching cannot. But it is a 20B model judging legal text, so treat it as a second reader, not a proof. It needs one extra API call per answer, and on Groq's free tier it is the slowest step (2,000 tokens per minute). An NLI cross-encoder was tried first and rejected: it missed the "family" error outright and scored many correct paraphrases ("45" vs "forty-five", corrections of a false premise) as unsupported.
* **Abstention is only as good as its features.** The confidence model uses verification and retrieval signals, and on this set they don't predict the remaining errors. It ships with a conservative hand-set prior. `eval.py --calibrate` refits it on your own questions, and saves the fit only if it beats the current model under leave-one-out cross-validation.
