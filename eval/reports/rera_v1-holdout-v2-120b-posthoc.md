# Eval report: rera_v1 · v2-120b-posthoc

2026-12-15 20:49 · end-to-end · 30 questions (holdout-2026: 26 answerable, 4 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=section, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=True, critic=openai/gpt-oss-safeguard-20b, abstain=calibrated, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `openai/gpt-oss-120b`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 71 | 0 | 2 | 4.13 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 119 | 0 | 0 | 5.77 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| overall_ok (every question) | **83.3%** | 70.0% – 96.7% |
| answer_accuracy (answerable) | **84.6%** | 69.2% – 96.2% |
| evidence_recall@context (what the LLM saw) | **88.5%** | 73.1% – 100.0% |
| evidence_recall@10 | **92.3%** | 80.8% – 100.0% |
| MRR@10 | **78.8%** | 64.7% – 91.0% |
| false_refusal_rate | **7.7%** | 0.0% – 19.2% |
| abstention_recall (refused or corrected | should refuse) | **75.0%** | 18.3% – 100.0% |
| abstention_precision (should refuse | refused) | **60.0%** | 0.0% – 100.0% |
| selective_accuracy (right | answered) | **88.0%** | 73.1% – 100.0% |
| coverage (answered / all) | **83.3%** | 70.0% – 93.3% |

## Claim verification

25 of 26 claims verified; 1 answers had a claim dropped; 0 refusals because no claim survived; 0 refusals on low confidence.

## Risk–coverage

AURC (area under the risk–coverage curve, lower is better): **0.153**

| Confidence ≥ | Coverage | Risk (wrong among answered) |
|---|---|---|
| 0.979 | 3.3% | 0.0% |
| 0.978 | 13.3% | 25.0% |
| 0.977 | 23.3% | 14.3% |
| 0.975 | 33.3% | 10.0% |
| 0.974 | 43.3% | 23.1% |
| 0.972 | 53.3% | 18.8% |
| 0.971 | 63.3% | 15.8% |
| 0.967 | 73.3% | 13.6% |
| 0.957 | 83.3% | 12.0% |

Calibration: shipped model, live confidences; threshold 0.5.

## Latency (ms)

| Stage | n | p50 | p95 |
|---|---|---|---|
| condense | 1 | 1 | 1 |
| retrieval | 30 | 20 | 48 |
| generation | 30 | 0 | 1 |
| verification | 30 | 1 | 5 |
| total | 30 | 34 | 20509 |

Approx. tokens per query (median, chars/4): in 1690, out 22.

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 14 | 12 | 85.7% |
| false_premise | 1 | 1 | 100.0% |
| follow_up | 1 | 0 | 0.0% |
| multi_hop | 1 | 0 | 0.0% |
| numeric | 7 | 7 | 100.0% |
| table | 3 | 3 | 100.0% |
| unanswerable_near_miss | 2 | 1 | 50.0% |
| unanswerable_offtopic | 1 | 1 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 1 | 0 | 0.0% |
| narrative | 16 | 13 | 81.2% |
| numeric | 10 | 9 | 90.0% |
| table | 3 | 3 | 100.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 25 |
| retrieval_miss | 1 |
| ranking_miss | 1 |
| generation_error | 2 |
| abstention_failure | 1 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-024 | generation_error | When is the promoter considered to be in default under the agreement? | The promoter is in default if it fails to give ready‑to‑move‑in possession within the stipulated time or if it discontinues its development  |
| act-007 | retrieval_miss | Who is included in 'family' under the Act? | I cannot find the answer in your document. |
| mh-008 | generation_error | Do the payment plan instalments from foundation to possession add up to the whole balance amount? | The instalments from foundation to possession total the entire balance amount. [1] |
| fu-006 | ranking_miss | What is the deadline for that? | I cannot find the answer in your document. |
| nm-010 | abstention_failure | What salary does the Chairperson of the Authority get? | The salary of the Chairperson of the Authority is to be prescribed and is not specified in the document. [1] |
