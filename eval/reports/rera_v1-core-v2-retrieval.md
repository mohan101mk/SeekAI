# Eval report: rera_v1 · v2-retrieval

2026-12-15 17:21 · retrieval-only · 40 questions (core: 30 answerable, 10 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=section, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=True, abstain=calibrated, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `none (retrieval only)`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 71 | 0 | 2 | 8.42 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 119 | 0 | 0 | 12.01 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| evidence_recall@context (what the LLM saw) | **90.0%** | 76.7% – 100.0% |
| evidence_recall@10 | **93.3%** | 83.3% – 100.0% |
| MRR@10 | **69.0%** | 55.8% – 81.4% |

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 10 | 10 | 100.0% |
| false_premise | 3 | 3 | 100.0% |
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
| narrative | 17 | 17 | 100.0% |
| numeric | 15 | 14 | 93.3% |
| table | 3 | 3 | 100.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 27 |
| retrieval_miss | 2 |
| ranking_miss | 1 |
| n/a | 10 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| act-017 | retrieval_miss | What share of the money collected from allottees must be deposited in a separate bank account? |  |
| mh-001 | retrieval_miss | Do the agreement for sale and the RERA Act agree on the defect liability period, and what is it? |  |
| mh-002 | ranking_miss | Absent local law, after which certificate must documents and plans be handed to the association under the Act, and under the agreement? |  |
