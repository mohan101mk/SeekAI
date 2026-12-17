# Eval report: rera_v1 · v2-qwen

2026-12-15 20:45 · end-to-end · 30 questions (holdout-2027: 27 answerable, 3 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=section, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=True, critic=openai/gpt-oss-safeguard-20b, abstain=calibrated, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `qwen/qwen3.8-27b`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 71 | 0 | 2 | 6.64 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 119 | 0 | 0 | 8.53 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| overall_ok (every question) | **86.7%** | 73.3% – 96.7% |
| answer_accuracy (answerable) | **85.2%** | 70.4% – 96.3% |
| evidence_recall@context (what the LLM saw) | **100.0%** | 100.0% – 100.0% |
| evidence_recall@10 | **100.0%** | 100.0% – 100.0% |
| MRR@10 | **84.0%** | 71.3% – 94.8% |
| false_refusal_rate | **7.4%** | 0.0% – 18.5% |
| abstention_recall (refused or corrected | should refuse) | **100.0%** | 100.0% – 100.0% |
| abstention_precision (should refuse | refused) | **60.0%** | 0.0% – 100.0% |
| selective_accuracy (right | answered) | **92.0%** | 80.0% – 100.0% |
| coverage (answered / all) | **83.3%** | 70.0% – 93.3% |

## Claim verification

31 of 34 claims verified; 3 answers had a claim dropped; 2 refusals because no claim survived; 0 refusals on low confidence.

## Risk–coverage

AURC (area under the risk–coverage curve, lower is better): **0.265**

| Confidence ≥ | Coverage | Risk (wrong among answered) |
|---|---|---|
| 0.984 | 3.3% | 100.0% |
| 0.982 | 13.3% | 50.0% |
| 0.981 | 23.3% | 28.6% |
| 0.975 | 33.3% | 20.0% |
| 0.974 | 43.3% | 15.4% |
| 0.973 | 53.3% | 12.5% |
| 0.970 | 63.3% | 10.5% |
| 0.969 | 73.3% | 9.1% |
| 0.959 | 83.3% | 8.0% |

Calibration: shipped model, live confidences; threshold 0.5.

## Latency (ms)

| Stage | n | p50 | p95 |
|---|---|---|---|
| condense | 1 | 4 | 4 |
| retrieval | 30 | 55 | 123 |
| generation | 30 | 569 | 1308 |
| verification | 30 | 2 | 4 |
| total | 30 | 21161 | 112947 |

Approx. tokens per query (median, chars/4): in 1678, out 29.

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 15 | 13 | 86.7% |
| false_premise | 1 | 1 | 100.0% |
| follow_up | 1 | 0 | 0.0% |
| multi_hop | 1 | 1 | 100.0% |
| numeric | 7 | 6 | 85.7% |
| table | 3 | 3 | 100.0% |
| unanswerable_near_miss | 1 | 1 | 100.0% |
| unanswerable_offtopic | 1 | 1 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 1 | 1 | 100.0% |
| narrative | 16 | 14 | 87.5% |
| numeric | 10 | 8 | 80.0% |
| table | 3 | 3 | 100.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 26 |
| false_refusal | 2 |
| generation_error | 2 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-033 | generation_error | Can the allottee remove a load-bearing wall of the apartment? | - The Allottee is prohibited from removing any wall, including outer and load-bearing walls, of the Apartment or Plot. [1] - Removing a wall |
| act-035 | generation_error | Can a promoter transfer majority rights in a project to a third party on its own? | - A promoter cannot transfer majority rights to a third party without specific consents. [1] - The transfer also requires the prior written  |
| act-040 | false_refusal | Under section 17, within how many days must documents and plans be handed to the association absent a local law? | I cannot find the answer in your document. |
| fu-002 | false_refusal | How many days does the promoter then have to fix them? | I cannot find the answer in your document. |
