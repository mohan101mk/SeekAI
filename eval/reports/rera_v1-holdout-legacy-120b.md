# Eval report: rera_v1 · legacy-120b

2026-12-15 17:41 · end-to-end · 30 questions (holdout-2026: 26 answerable, 4 must-refuse) · corpus `rera-v1`

**Pipeline:** name=legacy, parser=basic, ocr=off, chunker=sentence, chunk_tokens=512, retrieval=dense, top_k=3, similarity_cutoff=0.4, router=False, generation=text, verify=False, abstain=cutoff, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `openai/gpt-oss-120b`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 38 | None | None | 1.99 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 94 | None | None | 3.47 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| overall_ok (every question) | **66.7%** | 50.0% – 83.3% |
| answer_accuracy (answerable) | **61.5%** | 42.3% – 80.8% |
| evidence_recall@context (what the LLM saw) | **38.5%** | 19.2% – 57.7% |
| evidence_recall@10 | **42.3%** | 23.1% – 61.5% |
| MRR@10 | **29.3%** | 15.4% – 44.2% |
| false_refusal_rate | **38.5%** | 19.2% – 57.7% |
| abstention_recall (refused or corrected | should refuse) | **100.0%** | 100.0% – 100.0% |
| abstention_precision (should refuse | refused) | **28.6%** | 7.1% – 54.6% |
| selective_accuracy (right | answered) | **100.0%** | 100.0% – 100.0% |
| coverage (answered / all) | **53.3%** | 36.7% – 70.0% |

## Latency (ms)

| Stage | n | p50 | p95 |
|---|---|---|---|
| condense | 1 | 2668 | 2668 |
| retrieval | 30 | 43 | 78 |
| generation | 30 | 8873 | 12139 |
| total | 30 | 8925 | 12654 |

Approx. tokens per query (median, chars/4): in 1389, out 24.

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 14 | 8 | 57.1% |
| false_premise | 1 | 1 | 100.0% |
| follow_up | 1 | 0 | 0.0% |
| multi_hop | 1 | 1 | 100.0% |
| numeric | 7 | 5 | 71.4% |
| table | 3 | 2 | 66.7% |
| unanswerable_near_miss | 2 | 2 | 100.0% |
| unanswerable_offtopic | 1 | 1 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 1 | 1 | 100.0% |
| narrative | 16 | 10 | 62.5% |
| numeric | 10 | 7 | 70.0% |
| table | 3 | 2 | 66.7% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 20 |
| parse_loss | 9 |
| ranking_miss | 1 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-046 | ranking_miss | What is the land area of the project in Schedule A? | I cannot find the answer in your document. |
| act-007 | parse_loss | Who is included in 'family' under the Act? | I cannot find the answer in your document. |
| act-019 | parse_loss | Within how many months after each financial year must the promoter's accounts be audited? | I cannot find the answer in your document. |
| act-023 | parse_loss | How much written notice must the Authority give before revoking a registration? | I cannot find the answer in your document. |
| act-026 | parse_loss | Does a real estate agent need a separate registration for every project in a State? | I cannot find the answer in your document. |
| act-033 | parse_loss | For consent purposes, how is someone who booked several apartments counted? | I cannot find the answer in your document. |
| act-048 | parse_loss | Can the Chairperson of the Authority be re-appointed? | I cannot find the answer in your document. |
| act-051 | parse_loss | Who has the casting vote at an Authority meeting when votes are tied? | I cannot find the answer in your document. |
| act-066 | parse_loss | Compensation under which sections is adjudged by the adjudicating officer? | I cannot find the answer in your document. |
| fu-006 | parse_loss | What is the deadline for that? | I cannot find the answer in your document. |
