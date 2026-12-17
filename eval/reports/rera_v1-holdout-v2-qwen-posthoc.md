# Eval report: rera_v1 · v2-qwen-posthoc

2026-12-15 20:46 · end-to-end · 30 questions (holdout-2027: 27 answerable, 3 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=section, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=True, critic=openai/gpt-oss-safeguard-20b, abstain=calibrated, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `qwen/qwen3.8-27b`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 71 | 0 | 2 | 4.39 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 119 | 0 | 0 | 5.69 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| overall_ok (every question) | **90.0%** | 80.0% – 100.0% |
| answer_accuracy (answerable) | **88.9%** | 77.8% – 100.0% |
| evidence_recall@context (what the LLM saw) | **100.0%** | 100.0% – 100.0% |
| evidence_recall@10 | **100.0%** | 100.0% – 100.0% |
| MRR@10 | **84.0%** | 71.3% – 94.8% |
| false_refusal_rate | **3.7%** | 0.0% – 11.5% |
| abstention_recall (refused or corrected | should refuse) | **100.0%** | 100.0% – 100.0% |
| abstention_precision (should refuse | refused) | **75.0%** | 18.3% – 100.0% |
| selective_accuracy (right | answered) | **92.3%** | 81.5% – 100.0% |
| coverage (answered / all) | **86.7%** | 73.3% – 96.7% |

## Claim verification

33 of 34 claims verified; 1 answers had a claim dropped; 1 refusals because no claim survived; 0 refusals on low confidence.

## Risk–coverage

AURC (area under the risk–coverage curve, lower is better): **0.200**

| Confidence ≥ | Coverage | Risk (wrong among answered) |
|---|---|---|
| 0.988 | 3.3% | 0.0% |
| 0.982 | 13.3% | 50.0% |
| 0.981 | 23.3% | 28.6% |
| 0.976 | 33.3% | 20.0% |
| 0.975 | 43.3% | 15.4% |
| 0.974 | 53.3% | 12.5% |
| 0.972 | 63.3% | 10.5% |
| 0.969 | 73.3% | 9.1% |
| 0.968 | 83.3% | 8.0% |
| 0.961 | 86.7% | 7.7% |

Calibration: shipped model, live confidences; threshold 0.5.

## Latency (ms)

| Stage | n | p50 | p95 |
|---|---|---|---|
| condense | 1 | 0 | 0 |
| retrieval | 30 | 30 | 61 |
| generation | 30 | 0 | 2 |
| verification | 30 | 1 | 2 |
| total | 30 | 32 | 435 |

Approx. tokens per query (median, chars/4): in 1678, out 33.

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 15 | 13 | 86.7% |
| false_premise | 1 | 1 | 100.0% |
| follow_up | 1 | 0 | 0.0% |
| multi_hop | 1 | 1 | 100.0% |
| numeric | 7 | 7 | 100.0% |
| table | 3 | 3 | 100.0% |
| unanswerable_near_miss | 1 | 1 | 100.0% |
| unanswerable_offtopic | 1 | 1 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 1 | 1 | 100.0% |
| narrative | 16 | 14 | 87.5% |
| numeric | 10 | 9 | 90.0% |
| table | 3 | 3 | 100.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 27 |
| false_refusal | 1 |
| generation_error | 2 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-033 | generation_error | Can the allottee remove a load-bearing wall of the apartment? | - The Allottee is prohibited from removing any wall, including outer and load-bearing walls, of the Apartment or Plot. [1] - Removing a wall |
| act-035 | generation_error | Can a promoter transfer majority rights in a project to a third party on its own? | - A promoter cannot transfer majority rights to a third party without specific consents. [1] - The transfer also requires the prior written  |
| fu-002 | false_refusal | How many days does the promoter then have to fix them? | I cannot find the answer in your document. |
