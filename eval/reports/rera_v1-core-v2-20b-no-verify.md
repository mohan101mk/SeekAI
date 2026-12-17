# Eval report: rera_v1 · v2-20b-no-verify

2026-12-15 20:52 · end-to-end · 40 questions (core: 30 answerable, 10 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=section, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=False, critic=off, abstain=calibrated, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `openai/gpt-oss-20b`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 71 | 0 | 2 | 4.28 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 119 | 0 | 0 | 5.85 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| overall_ok (every question) | **87.5%** | 77.5% – 97.5% |
| answer_accuracy (answerable) | **86.7%** | 73.3% – 96.7% |
| evidence_recall@context (what the LLM saw) | **90.0%** | 76.7% – 100.0% |
| evidence_recall@10 | **93.3%** | 83.3% – 100.0% |
| MRR@10 | **69.0%** | 55.8% – 81.4% |
| false_refusal_rate | **6.7%** | 0.0% – 17.2% |
| abstention_recall (refused or corrected | should refuse) | **90.0%** | 66.7% – 100.0% |
| abstention_precision (should refuse | refused) | **80.0%** | 50.0% – 100.0% |
| selective_accuracy (right | answered) | **90.0%** | 78.8% – 100.0% |
| coverage (answered / all) | **75.0%** | 60.0% – 87.5% |

## Claim verification

32 of 32 claims verified; 0 answers had a claim dropped; 0 refusals because no claim survived; 0 refusals on low confidence.

## Risk–coverage

AURC (area under the risk–coverage curve, lower is better): **0.059**

| Confidence ≥ | Coverage | Risk (wrong among answered) |
|---|---|---|
| 0.985 | 2.5% | 0.0% |
| 0.980 | 10.0% | 0.0% |
| 0.978 | 17.5% | 0.0% |
| 0.978 | 25.0% | 10.0% |
| 0.977 | 32.5% | 7.7% |
| 0.977 | 40.0% | 6.2% |
| 0.976 | 47.5% | 5.3% |
| 0.975 | 55.0% | 9.1% |
| 0.974 | 62.5% | 12.0% |
| 0.970 | 70.0% | 10.7% |
| 0.966 | 75.0% | 10.0% |

Calibration: shipped model, live confidences; threshold 0.5.

## Latency (ms)

| Stage | n | p50 | p95 |
|---|---|---|---|
| condense | 3 | 0 | 0 |
| retrieval | 40 | 15 | 38 |
| generation | 40 | 0 | 1 |
| verification | 40 | 0 | 0 |
| total | 40 | 16 | 39 |

Approx. tokens per query (median, chars/4): in 1731, out 18.

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 10 | 9 | 90.0% |
| false_premise | 3 | 2 | 66.7% |
| follow_up | 3 | 3 | 100.0% |
| multi_hop | 4 | 2 | 50.0% |
| numeric | 11 | 10 | 90.9% |
| table | 2 | 2 | 100.0% |
| unanswerable_near_miss | 5 | 5 | 100.0% |
| unanswerable_offtopic | 2 | 2 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 5 | 3 | 60.0% |
| narrative | 17 | 15 | 88.2% |
| numeric | 15 | 14 | 93.3% |
| table | 3 | 3 | 100.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 35 |
| retrieval_miss | 2 |
| ranking_miss | 1 |
| generation_error | 1 |
| abstention_failure | 1 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| act-017 | retrieval_miss | What share of the money collected from allottees must be deposited in a separate bank account? | I cannot find the answer in your document. |
| act-041 | generation_error | What does section 18 entitle an allottee to if they withdraw after the promoter fails to deliver? | The allottee may withdraw and receive the amount paid back with interest at the prescribed rate. [1] |
| mh-001 | retrieval_miss | Do the agreement for sale and the RERA Act agree on the defect liability period, and what is it? | I cannot find the answer in your document. |
| mh-002 | ranking_miss | Absent local law, after which certificate must documents and plans be handed to the association under the Act, and under the agreement? | Documents and plans must be handed to the association within thirty days after obtaining the occupancy certificate. [1] |
| fp-001 | abstention_failure | Why does the agreement let the promoter charge tax increases that arise after the scheduled completion date? | The agreement permits tax increases after the scheduled completion date. [1] |
