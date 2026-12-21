# Eval report: rera_v1 · full-v2-120b-reference-judge

2026-12-21 00:45 · end-to-end · 100 questions (all: 100 answerable, 0 must-refuse) · corpus `rera-v1`

> **Incomplete run:** openai/gpt-oss-120b: daily request quota used up (resets in 24h0m0s)

**Answer grading:** reference-judge-v1 using `openai/gpt-oss-20b`.

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=section, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=True, critic=openai/gpt-oss-safeguard-20b, abstain=calibrated, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `openai/gpt-oss-120b`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 86 | 0 | 2 | 14.01 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 144 | 0 | 0 | 16.67 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| overall_ok (every question) | **84.0%** | 77.0% – 91.0% |
| answer_accuracy (answerable) | **84.0%** | 77.0% – 91.0% |
| evidence_recall@context (what the LLM saw) | **95.0%** | 90.0% – 99.0% |
| evidence_recall@10 | **97.0%** | 93.0% – 100.0% |
| MRR@10 | **84.3%** | 78.4% – 89.9% |
| false_refusal_rate | **7.0%** | 3.0% – 12.0% |
| abstention_recall (refused or corrected | should refuse) | **–** | – – – |
| abstention_precision (should refuse | refused) | **0.0%** | 0.0% – 0.0% |
| selective_accuracy (right | answered) | **90.3%** | 83.7% – 95.7% |
| coverage (answered / all) | **93.0%** | 88.0% – 97.0% |

## Claim verification

94 of 100 claims verified; 6 answers had a claim dropped; 4 refusals because no claim survived; 0 refusals on low confidence.

## Risk–coverage

AURC (area under the risk–coverage curve, lower is better): **0.098**

| Confidence ≥ | Coverage | Risk (wrong among answered) |
|---|---|---|
| 0.849 | 1.0% | 0.0% |
| 0.839 | 12.0% | 8.3% |
| 0.832 | 23.0% | 8.7% |
| 0.823 | 34.0% | 8.8% |
| 0.820 | 45.0% | 11.1% |
| 0.816 | 56.0% | 10.7% |
| 0.810 | 67.0% | 9.0% |
| 0.800 | 78.0% | 7.7% |
| 0.781 | 89.0% | 9.0% |
| 0.517 | 93.0% | 9.7% |

Calibration: shipped model, live confidences; threshold 0.5.

## Latency (ms)

| Stage | n | p50 | p95 |
|---|---|---|---|
| retrieval | 100 | 52 | 408 |
| generation | 100 | 616 | 842 |
| verification | 98 | 2 | 12 |
| total | 100 | 21141 | 21814 |

Approx. tokens per query (median, chars/4): in 1412, out 20.

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 63 | 51 | 81.0% |
| numeric | 20 | 18 | 90.0% |
| table | 17 | 15 | 88.2% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 1 | 1 | 100.0% |
| narrative | 56 | 44 | 78.6% |
| numeric | 25 | 23 | 92.0% |
| table | 18 | 16 | 88.9% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 84 |
| retrieval_miss | 1 |
| ranking_miss | 2 |
| false_refusal | 4 |
| generation_error | 9 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-005 | generation_error | Where in the Act are the 'Common Areas' referred to in the agreement described? | The Act defines “common areas” as the land, staircases, lifts, basements, parks, utilities and other portions necessary for maintenance and  |
| ag-006 | false_refusal | If the final carpet area turns out smaller, within how many days must the promoter refund the excess money? | I cannot find the answer in your document. |
| ag-010 | false_refusal | Is the total price in the agreement escalation-free? | I cannot find the answer in your document. |
| ag-022 | generation_error | If possession is delayed and the allottee does not withdraw, what does the promoter owe? | The promoter must pay the allottee interest for every month of delay until possession is handed over. [1] |
| ag-024 | generation_error | When is the promoter considered to be in default under the agreement? | The promoter is also in default if its developer registration is suspended or revoked. [1] |
| ag-030 | generation_error | Who pays for maintaining essential services before the association of allottees takes over? | The promoter pays for maintaining essential services before the association takes over. [1] |
| ag-038 | ranking_miss | How is an allottee's proportionate share of common payments calculated? | I cannot find the answer in your document. |
| ag-043 | generation_error | Which laws must an allottee living outside India comply with for payments? | The allottee must comply with the Foreign Exchange Management Act, 1999, the Reserve Bank of India Act, 1934 and the rules and regulations m |
| ag-056 | generation_error | What kitchen platform is specified? | The kitchen platform is a granite top. [1] |
| ag-059 | generation_error | What generator backup is provided for each flat? | Each flat is provided with a 500‑watt generator for 24‑hour water supply. [1] |
| act-003 | false_refusal | Which State did the Act originally not extend to? | I cannot find the answer in your document. |
| act-007 | retrieval_miss | Who is included in 'family' under the Act? | I cannot find the answer in your document. |
| act-017 | ranking_miss | What share of the money collected from allottees must be deposited in a separate bank account? | I cannot find the answer in your document. |
| act-021 | generation_error | What happens if the Authority neither grants nor rejects a registration application in time? | The project is deemed to have been registered. [1] |
| act-024 | generation_error | What happens to the project bank account when a registration is revoked? | The project bank account is frozen. [1] |
| act-026 | false_refusal | Does a real estate agent need a separate registration for every project in a State? | I cannot find the answer in your document. |
