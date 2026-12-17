# Eval report: rera_v1 · v2-no-router-retrieval

2026-12-15 17:21 · retrieval-only · 175 questions (all: 149 answerable, 26 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=section, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=False, generation=claims, verify=True, abstain=calibrated, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `none (retrieval only)`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 71 | 0 | 2 | 8.59 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 119 | 0 | 0 | 11.96 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| evidence_recall@context (what the LLM saw) | **94.6%** | 90.6% – 98.0% |
| evidence_recall@10 | **96.0%** | 92.6% – 98.7% |
| MRR@10 | **78.5%** | 73.3% – 83.7% |

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 76 | 74 | 97.4% |
| false_premise | 8 | 8 | 100.0% |
| follow_up | 6 | 6 | 100.0% |
| multi_hop | 9 | 6 | 66.7% |
| numeric | 41 | 38 | 92.7% |
| table | 17 | 17 | 100.0% |
| unanswerable_near_miss | 12 | 12 | 100.0% |
| unanswerable_offtopic | 6 | 6 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 8 | 6 | 75.0% |
| narrative | 86 | 83 | 96.5% |
| numeric | 61 | 58 | 95.1% |
| table | 20 | 20 | 100.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 141 |
| retrieval_miss | 6 |
| ranking_miss | 2 |
| n/a | 26 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-004 | retrieval_miss | Which section of the Act must the promoter comply with before changing the approved plans? |  |
| ag-020 | retrieval_miss | Absent a local law, within how many days must the promoter hand over documents and plans to the association under the agreement? |  |
| act-007 | retrieval_miss | Who is included in 'family' under the Act? |  |
| act-017 | retrieval_miss | What share of the money collected from allottees must be deposited in a separate bank account? |  |
| act-034 | ranking_miss | Under the Act, within what period after possession can an allottee report structural defects? |  |
| mh-001 | retrieval_miss | Do the agreement for sale and the RERA Act agree on the defect liability period, and what is it? |  |
| mh-002 | ranking_miss | Absent local law, after which certificate must documents and plans be handed to the association under the Act, and under the agreement? |  |
| mh-003 | retrieval_miss | The agreement says delay interest is paid 'at the rate prescribed in the Rules'. Which Rules are those? |  |
