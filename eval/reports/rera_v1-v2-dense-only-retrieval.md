# Eval report: rera_v1 · v2-dense-only-retrieval

2026-12-15 17:20 · retrieval-only · 175 questions (all: 149 answerable, 26 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=section, chunk_tokens=350, retrieval=dense, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=True, abstain=calibrated, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `none (retrieval only)`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 71 | 0 | 2 | 4.35 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 119 | 0 | 0 | 6.48 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| evidence_recall@context (what the LLM saw) | **81.9%** | 75.2% – 87.9% |
| evidence_recall@10 | **94.6%** | 90.6% – 98.0% |
| MRR@10 | **67.9%** | 61.8% – 74.3% |

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 76 | 61 | 80.3% |
| false_premise | 8 | 8 | 100.0% |
| follow_up | 6 | 5 | 83.3% |
| multi_hop | 9 | 4 | 44.4% |
| numeric | 41 | 36 | 87.8% |
| table | 17 | 16 | 94.1% |
| unanswerable_near_miss | 12 | 12 | 100.0% |
| unanswerable_offtopic | 6 | 6 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 8 | 4 | 50.0% |
| narrative | 86 | 71 | 82.6% |
| numeric | 61 | 54 | 88.5% |
| table | 20 | 19 | 95.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 122 |
| retrieval_miss | 8 |
| ranking_miss | 19 |
| n/a | 26 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-004 | retrieval_miss | Which section of the Act must the promoter comply with before changing the approved plans? |  |
| ag-005 | ranking_miss | Where in the Act are the 'Common Areas' referred to in the agreement described? |  |
| ag-011 | ranking_miss | Can an increase in taxes after the scheduled completion date be charged to the allottee? |  |
| ag-020 | retrieval_miss | Absent a local law, within how many days must the promoter hand over documents and plans to the association under the agreement? |  |
| ag-022 | ranking_miss | If possession is delayed and the allottee does not withdraw, what does the promoter owe? |  |
| ag-023 | ranking_miss | What does 'ready to move in possession' mean in the agreement? |  |
| ag-050 | ranking_miss | What instalment is due after the brick work is completed? |  |
| act-005 | ranking_miss | Does carpet area include the area under internal partition walls? |  |
| act-006 | ranking_miss | How does the Act define a 'garage'? |  |
| act-007 | retrieval_miss | Who is included in 'family' under the Act? |  |
| act-008 | ranking_miss | What does 'day' mean in the Act? |  |
| act-009 | ranking_miss | Is standing timber 'immovable property' under the Act? |  |
| act-013 | ranking_miss | Up to what land area is a project exempt from RERA registration? |  |
| act-017 | retrieval_miss | What share of the money collected from allottees must be deposited in a separate bank account? |  |
| act-023 | ranking_miss | How much written notice must the Authority give before revoking a registration? |  |
| act-033 | ranking_miss | For consent purposes, how is someone who booked several apartments counted? |  |
| act-034 | ranking_miss | Under the Act, within what period after possession can an allottee report structural defects? |  |
| act-038 | ranking_miss | When is the insurance transferred to the allottee? |  |
| act-043 | ranking_miss | Must allottees take part in forming an association of allottees? |  |
| act-066 | ranking_miss | Compensation under which sections is adjudged by the adjudicating officer? |  |
| act-067 | ranking_miss | Who can be appointed as an adjudicating officer? |  |
| mh-001 | retrieval_miss | Do the agreement for sale and the RERA Act agree on the defect liability period, and what is it? |  |
| mh-002 | retrieval_miss | Absent local law, after which certificate must documents and plans be handed to the association under the Act, and under the agreement? |  |
| mh-003 | retrieval_miss | The agreement says delay interest is paid 'at the rate prescribed in the Rules'. Which Rules are those? |  |
| mh-004 | ranking_miss | Who settles disputes under the agreement for sale, and who is eligible to be appointed to that role under the Act? |  |
| mh-006 | retrieval_miss | Does the agreement's list of force majeure events match the Act's definition? |  |
| fu-003 | ranking_miss | What about the Members? |  |
