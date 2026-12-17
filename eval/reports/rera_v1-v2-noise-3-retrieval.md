# Eval report: rera_v1 · v2-noise-3-retrieval

2026-12-15 17:24 · retrieval-only · 175 questions (all: 149 answerable, 26 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=section, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=True, abstain=calibrated, abstain_threshold=0.5, noise=0.03

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `none (retrieval only)`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 70 | 0 | 2 | 4.57 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 116 | 0 | 0 | 6.91 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| evidence_recall@context (what the LLM saw) | **87.2%** | 81.2% – 92.6% |
| evidence_recall@10 | **91.3%** | 86.6% – 95.3% |
| MRR@10 | **71.6%** | 65.9% – 77.5% |

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 76 | 66 | 86.8% |
| false_premise | 8 | 8 | 100.0% |
| follow_up | 6 | 6 | 100.0% |
| multi_hop | 9 | 5 | 55.6% |
| numeric | 41 | 36 | 87.8% |
| table | 17 | 17 | 100.0% |
| unanswerable_near_miss | 12 | 12 | 100.0% |
| unanswerable_offtopic | 6 | 6 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 8 | 5 | 62.5% |
| narrative | 86 | 76 | 88.4% |
| numeric | 61 | 55 | 90.2% |
| table | 20 | 20 | 100.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 130 |
| parse_loss | 3 |
| retrieval_miss | 10 |
| ranking_miss | 6 |
| n/a | 26 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-004 | retrieval_miss | Which section of the Act must the promoter comply with before changing the approved plans? |  |
| ag-023 | ranking_miss | What does 'ready to move in possession' mean in the agreement? |  |
| ag-028 | parse_loss | According to the agreement for sale, within how many years of possession must a structural defect be reported to the promoter? |  |
| ag-038 | ranking_miss | How is an allottee's proportionate share of common payments calculated? |  |
| ag-042 | ranking_miss | Which payment instruments can the allottee use? |  |
| act-008 | ranking_miss | What does 'day' mean in the Act? |  |
| act-009 | parse_loss | Is standing timber 'immovable property' under the Act? |  |
| act-010 | retrieval_miss | How is the interest rate an allottee pays on default related to the rate the promoter pays? |  |
| act-016 | ranking_miss | How is a project developed in phases treated for registration? |  |
| act-017 | ranking_miss | What share of the money collected from allottees must be deposited in a separate bank account? |  |
| act-034 | retrieval_miss | Under the Act, within what period after possession can an allottee report structural defects? |  |
| act-043 | retrieval_miss | Must allottees take part in forming an association of allottees? |  |
| act-045 | retrieval_miss | Apart from the Chairperson, what is the minimum number of whole-time Members of the Authority? |  |
| act-049 | retrieval_miss | How much notice must a Member give to resign from the Authority? |  |
| act-067 | retrieval_miss | Who can be appointed as an adjudicating officer? |  |
| mh-001 | parse_loss | Do the agreement for sale and the RERA Act agree on the defect liability period, and what is it? |  |
| mh-003 | retrieval_miss | The agreement says delay interest is paid 'at the rate prescribed in the Rules'. Which Rules are those? |  |
| mh-004 | retrieval_miss | Who settles disputes under the agreement for sale, and who is eligible to be appointed to that role under the Act? |  |
| mh-006 | retrieval_miss | Does the agreement's list of force majeure events match the Act's definition? |  |
