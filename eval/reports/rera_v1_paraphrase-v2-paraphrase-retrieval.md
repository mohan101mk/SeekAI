# Eval report: rera_v1_paraphrase · v2-paraphrase-retrieval

2026-12-15 17:26 · retrieval-only · 27 questions (all: 27 answerable, 0 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=section, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=True, abstain=calibrated, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `none (retrieval only)`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 71 | 0 | 2 | 4.37 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 119 | 0 | 0 | 6.25 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| evidence_recall@context (what the LLM saw) | **85.2%** | 70.4% – 96.3% |
| evidence_recall@10 | **85.2%** | 70.4% – 96.3% |
| MRR@10 | **55.9%** | 41.4% – 70.7% |

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 10 | 8 | 80.0% |
| multi_hop | 4 | 4 | 100.0% |
| numeric | 11 | 10 | 90.9% |
| table | 2 | 1 | 50.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 4 | 4 | 100.0% |
| narrative | 14 | 11 | 78.6% |
| numeric | 8 | 8 | 100.0% |
| table | 1 | 0 | 0.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 23 |
| retrieval_miss | 4 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-022-p | retrieval_miss | Handover is late but I still want the flat. What does the developer owe me? |  |
| ag-036-p | retrieval_miss | If I never sign the agreement even after a reminder, do I get my deposit back with interest? |  |
| ag-052-p | retrieval_miss | Which concrete mix is used for the building frame? |  |
| act-061-p | retrieval_miss | What's the fine for selling flats in an unregistered project? |  |
