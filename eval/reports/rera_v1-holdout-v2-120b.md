# Eval report: rera_v1 · v2-120b

2026-12-15 17:48 · end-to-end · 30 questions (holdout-2026: 26 answerable, 4 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=section, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=True, abstain=calibrated, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `openai/gpt-oss-120b`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 71 | 0 | 2 | 4.19 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 119 | 0 | 0 | 5.71 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| overall_ok (every question) | **70.0%** | 53.3% – 86.7% |
| answer_accuracy (answerable) | **69.2%** | 50.0% – 84.6% |
| evidence_recall@context (what the LLM saw) | **88.5%** | 73.1% – 100.0% |
| evidence_recall@10 | **92.3%** | 80.8% – 100.0% |
| MRR@10 | **78.8%** | 64.7% – 91.0% |
| false_refusal_rate | **19.2%** | 4.2% – 35.7% |
| abstention_recall (refused or corrected | should refuse) | **75.0%** | 18.3% – 100.0% |
| abstention_precision (should refuse | refused) | **37.5%** | 0.0% – 75.0% |
| selective_accuracy (right | answered) | **81.8%** | 63.6% – 95.8% |
| coverage (answered / all) | **73.3%** | 56.7% – 86.7% |

## Claim verification

22 of 26 claims verified; 4 answers had a claim dropped; 4 refusals because no claim survived; 0 refusals on low confidence.

## Risk–coverage

AURC (area under the risk–coverage curve, lower is better): **0.217**

| Confidence ≥ | Coverage | Risk (wrong among answered) |
|---|---|---|
| 0.979 | 3.3% | 0.0% |
| 0.978 | 10.0% | 33.3% |
| 0.977 | 16.7% | 20.0% |
| 0.975 | 23.3% | 14.3% |
| 0.974 | 30.0% | 22.2% |
| 0.972 | 36.7% | 27.3% |
| 0.972 | 43.3% | 23.1% |
| 0.971 | 50.0% | 20.0% |
| 0.969 | 56.7% | 17.6% |
| 0.967 | 63.3% | 21.1% |
| 0.966 | 70.0% | 19.1% |
| 0.957 | 73.3% | 18.2% |

Calibration: shipped model, live confidences; threshold 0.5.

## Latency (ms)

| Stage | n | p50 | p95 |
|---|---|---|---|
| condense | 1 | 4 | 4 |
| retrieval | 30 | 42 | 66 |
| generation | 30 | 13082 | 17910 |
| verification | 30 | 2 | 592 |
| total | 30 | 13145 | 17975 |

Approx. tokens per query (median, chars/4): in 1690, out 19.

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 14 | 10 | 71.4% |
| false_premise | 1 | 1 | 100.0% |
| follow_up | 1 | 0 | 0.0% |
| multi_hop | 1 | 0 | 0.0% |
| numeric | 7 | 5 | 71.4% |
| table | 3 | 3 | 100.0% |
| unanswerable_near_miss | 2 | 1 | 50.0% |
| unanswerable_offtopic | 1 | 1 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 1 | 0 | 0.0% |
| narrative | 16 | 11 | 68.8% |
| numeric | 10 | 7 | 70.0% |
| table | 3 | 3 | 100.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 21 |
| retrieval_miss | 2 |
| ranking_miss | 1 |
| false_refusal | 3 |
| generation_error | 2 |
| abstention_failure | 1 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-020 | retrieval_miss | Absent a local law, within how many days must the promoter hand over documents and plans to the association under the agreement? | I cannot find the answer in your document. |
| ag-024 | generation_error | When is the promoter considered to be in default under the agreement? | The promoter is in default if it fails to give ready‑to‑move‑in possession within the stipulated time or if it discontinues its development  |
| act-007 | retrieval_miss | Who is included in 'family' under the Act? | 'Family' includes a Hindu undivided family. [1] |
| act-048 | false_refusal | Can the Chairperson of the Authority be re-appointed? | I cannot find the answer in your document. |
| act-060 | false_refusal | Within how many days can a party appeal to the High Court against an Appellate Tribunal order? | I cannot find the answer in your document. |
| act-066 | false_refusal | Compensation under which sections is adjudged by the adjudicating officer? | I cannot find the answer in your document. |
| mh-008 | generation_error | Do the payment plan instalments from foundation to possession add up to the whole balance amount? | The instalments from foundation to possession total the entire balance amount. [1] |
| fu-006 | ranking_miss | What is the deadline for that? | I cannot find the answer in your document. |
| nm-010 | abstention_failure | What salary does the Chairperson of the Authority get? | The salary of the Chairperson of the Authority is to be prescribed and is not specified in the document. [1] |
