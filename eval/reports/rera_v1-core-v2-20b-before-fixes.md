# Eval report: rera_v1 · v2-20b

2026-12-15 17:32 · end-to-end · 40 questions (core: 30 answerable, 10 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=section, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=True, abstain=calibrated, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `openai/gpt-oss-20b`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 71 | 0 | 2 | 5.54 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 119 | 0 | 0 | 8.14 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| overall_ok (every question) | **82.5%** | 70.0% – 92.5% |
| answer_accuracy (answerable) | **80.0%** | 66.7% – 93.3% |
| evidence_recall@context (what the LLM saw) | **90.0%** | 76.7% – 100.0% |
| evidence_recall@10 | **93.3%** | 83.3% – 100.0% |
| MRR@10 | **69.0%** | 55.8% – 81.4% |
| false_refusal_rate | **13.3%** | 3.1% – 26.7% |
| abstention_recall (refused or corrected | should refuse) | **90.0%** | 66.7% – 100.0% |
| abstention_precision (should refuse | refused) | **66.7%** | 37.5% – 91.7% |
| selective_accuracy (right | answered) | **89.3%** | 76.9% – 100.0% |
| coverage (answered / all) | **70.0%** | 55.0% – 85.0% |

## Claim verification

29 of 32 claims verified; 3 answers had a claim dropped; 2 refusals because no claim survived; 0 refusals on low confidence.

## Risk–coverage

AURC (area under the risk–coverage curve, lower is better): **0.332**

| Confidence ≥ | Coverage | Risk (wrong among answered) |
|---|---|---|
| 0.926 | 2.5% | 100.0% |
| 0.890 | 10.0% | 75.0% |
| 0.890 | 17.5% | 42.9% |
| 0.889 | 25.0% | 30.0% |
| 0.889 | 32.5% | 23.1% |
| 0.889 | 40.0% | 18.8% |
| 0.889 | 47.5% | 15.8% |
| 0.889 | 55.0% | 13.6% |
| 0.889 | 62.5% | 12.0% |
| 0.889 | 70.0% | 10.7% |

Calibration: eval.py --calibrate, 28 questions, leave-one-out, utility = right - 2*wrong; threshold 0.889.

## Latency (ms)

| Stage | n | p50 | p95 |
|---|---|---|---|
| condense | 3 | 2 | 8 |
| retrieval | 40 | 56 | 242 |
| generation | 40 | 13131 | 17752 |
| verification | 40 | 1 | 6 |
| total | 40 | 13256 | 17868 |

Approx. tokens per query (median, chars/4): in 1731, out 18.

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 10 | 9 | 90.0% |
| false_premise | 3 | 2 | 66.7% |
| follow_up | 3 | 3 | 100.0% |
| multi_hop | 4 | 1 | 25.0% |
| numeric | 11 | 9 | 81.8% |
| table | 2 | 2 | 100.0% |
| unanswerable_near_miss | 5 | 5 | 100.0% |
| unanswerable_offtopic | 2 | 2 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 5 | 2 | 40.0% |
| narrative | 17 | 15 | 88.2% |
| numeric | 15 | 13 | 86.7% |
| table | 3 | 3 | 100.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 33 |
| retrieval_miss | 2 |
| ranking_miss | 1 |
| false_refusal | 1 |
| generation_error | 2 |
| abstention_failure | 1 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-006 | false_refusal | If the final carpet area turns out smaller, within how many days must the promoter refund the excess money? | I cannot find the answer in your document. |
| act-017 | retrieval_miss | What share of the money collected from allottees must be deposited in a separate bank account? | I cannot find the answer in your document. |
| act-041 | generation_error | What does section 18 entitle an allottee to if they withdraw after the promoter fails to deliver? | The allottee may withdraw and receive the amount paid back with interest at the prescribed rate. [1] |
| mh-001 | retrieval_miss | Do the agreement for sale and the RERA Act agree on the defect liability period, and what is it? | I cannot find the answer in your document. |
| mh-002 | ranking_miss | Absent local law, after which certificate must documents and plans be handed to the association under the Act, and under the agreement? | I cannot find the answer in your document. |
| mh-004 | generation_error | Who settles disputes under the agreement for sale, and who is eligible to be appointed to that role under the Act? | Disputes are settled by mutual discussion or by an adjudicating officer appointed under the Act. [1] |
| fp-001 | abstention_failure | Why does the agreement let the promoter charge tax increases that arise after the scheduled completion date? | The agreement permits tax increases after the scheduled completion date. [1] |
