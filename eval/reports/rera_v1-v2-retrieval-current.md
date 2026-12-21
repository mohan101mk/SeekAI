# Eval report: rera_v1 · v2-retrieval-current

2026-12-21 00:03 · retrieval-only · 175 questions (all: 149 answerable, 26 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=section, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=True, critic=openai/gpt-oss-safeguard-20b, abstain=calibrated, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `none (retrieval only)`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 86 | 0 | 2 | 13.21 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 144 | 0 | 0 | 14.61 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| evidence_recall@context (what the LLM saw) | **94.0%** | 89.9% – 97.3% |
| evidence_recall@10 | **96.0%** | 92.6% – 98.7% |
| MRR@10 | **80.0%** | 74.6% – 84.8% |

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 76 | 70 | 92.1% |
| false_premise | 8 | 8 | 100.0% |
| follow_up | 6 | 6 | 100.0% |
| multi_hop | 9 | 7 | 77.8% |
| numeric | 41 | 40 | 97.6% |
| table | 17 | 17 | 100.0% |
| unanswerable_near_miss | 12 | 12 | 100.0% |
| unanswerable_offtopic | 6 | 6 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 8 | 7 | 87.5% |
| narrative | 86 | 79 | 91.9% |
| numeric | 61 | 60 | 98.4% |
| table | 20 | 20 | 100.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 140 |
| parse_loss | 1 |
| retrieval_miss | 5 |
| ranking_miss | 3 |
| n/a | 26 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-001 | parse_loss | Which Act does the agreement for sale define as the 'Act'? |  |
| ag-004 | retrieval_miss | Which section of the Act must the promoter comply with before changing the approved plans? |  |
| ag-038 | ranking_miss | How is an allottee's proportionate share of common payments calculated? |  |
| act-007 | retrieval_miss | Who is included in 'family' under the Act? |  |
| act-017 | ranking_miss | What share of the money collected from allottees must be deposited in a separate bank account? |  |
| act-043 | ranking_miss | Must allottees take part in forming an association of allottees? |  |
| act-067 | retrieval_miss | Who can be appointed as an adjudicating officer? |  |
| mh-003 | retrieval_miss | The agreement says delay interest is paid 'at the rate prescribed in the Rules'. Which Rules are those? |  |
| mh-004 | retrieval_miss | Who settles disputes under the agreement for sale, and who is eligible to be appointed to that role under the Act? |  |
