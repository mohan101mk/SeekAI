# Eval report: rera_v1 · v2-sentence-chunks-retrieval

2026-12-15 17:20 · retrieval-only · 175 questions (all: 149 answerable, 26 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=sentence, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=True, abstain=calibrated, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `none (retrieval only)`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 39 | 0 | 2 | 4.17 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 88 | 0 | 0 | 5.76 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| evidence_recall@context (what the LLM saw) | **86.6%** | 80.5% – 91.9% |
| evidence_recall@10 | **95.3%** | 91.9% – 98.7% |
| MRR@10 | **73.8%** | 67.7% – 79.6% |

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 76 | 67 | 88.2% |
| false_premise | 8 | 8 | 100.0% |
| follow_up | 6 | 4 | 66.7% |
| multi_hop | 9 | 5 | 55.6% |
| numeric | 41 | 37 | 90.2% |
| table | 17 | 16 | 94.1% |
| unanswerable_near_miss | 12 | 12 | 100.0% |
| unanswerable_offtopic | 6 | 6 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 8 | 6 | 75.0% |
| narrative | 86 | 77 | 89.5% |
| numeric | 61 | 53 | 86.9% |
| table | 20 | 19 | 95.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 129 |
| retrieval_miss | 7 |
| ranking_miss | 13 |
| n/a | 26 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-001 | ranking_miss | Which Act does the agreement for sale define as the 'Act'? |  |
| ag-005 | ranking_miss | Where in the Act are the 'Common Areas' referred to in the agreement described? |  |
| ag-022 | ranking_miss | If possession is delayed and the allottee does not withdraw, what does the promoter owe? |  |
| ag-036 | ranking_miss | If the allottee never signs the agreement despite a notice, what happens to the money already deposited? |  |
| ag-039 | ranking_miss | How must notices between the allottee and the promoter be sent? |  |
| ag-042 | ranking_miss | Which payment instruments can the allottee use? |  |
| ag-046 | retrieval_miss | What is the land area of the project in Schedule A? |  |
| act-003 | retrieval_miss | Which State did the Act originally not extend to? |  |
| act-007 | retrieval_miss | Who is included in 'family' under the Act? |  |
| act-017 | retrieval_miss | What share of the money collected from allottees must be deposited in a separate bank account? |  |
| act-028 | ranking_miss | How often must the promoter update the list of apartments booked on the Authority's website? |  |
| act-034 | ranking_miss | Under the Act, within what period after possession can an allottee report structural defects? |  |
| act-039 | ranking_miss | Under the Act, in the absence of local law, how soon after the occupancy certificate must the conveyance deed be executed? |  |
| act-061 | ranking_miss | What is the maximum penalty for a promoter who contravenes section 3 (registration)? |  |
| mh-001 | ranking_miss | Do the agreement for sale and the RERA Act agree on the defect liability period, and what is it? |  |
| mh-003 | retrieval_miss | The agreement says delay interest is paid 'at the rate prescribed in the Rules'. Which Rules are those? |  |
| mh-005 | retrieval_miss | If a promoter advertised this project without registering it, what is the maximum penalty under the Act? |  |
| mh-006 | ranking_miss | Does the agreement's list of force majeure events match the Act's definition? |  |
| fu-003 | ranking_miss | What about the Members? |  |
| fu-006 | retrieval_miss | What is the deadline for that? |  |
