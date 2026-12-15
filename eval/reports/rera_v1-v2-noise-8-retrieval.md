# Eval report: rera_v1 · v2-noise-8-retrieval

2026-12-15 17:25 · retrieval-only · 175 questions (all: 149 answerable, 26 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=auto, chunker=section, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=True, abstain=calibrated, abstain_threshold=0.5, noise=0.08

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `none (retrieval only)`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 68 | 0 | 2 | 4.87 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 112 | 0 | 0 | 7.48 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| evidence_recall@context (what the LLM saw) | **63.1%** | 55.0% – 70.5% |
| evidence_recall@10 | **65.1%** | 57.0% – 72.5% |
| MRR@10 | **51.7%** | 44.5% – 58.9% |

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 76 | 49 | 64.5% |
| false_premise | 8 | 8 | 100.0% |
| follow_up | 6 | 5 | 83.3% |
| multi_hop | 9 | 2 | 22.2% |
| numeric | 41 | 25 | 61.0% |
| table | 17 | 13 | 76.5% |
| unanswerable_near_miss | 12 | 12 | 100.0% |
| unanswerable_offtopic | 6 | 6 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 8 | 1 | 12.5% |
| narrative | 86 | 61 | 70.9% |
| numeric | 61 | 43 | 70.5% |
| table | 20 | 15 | 75.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 94 |
| parse_loss | 44 |
| retrieval_miss | 8 |
| ranking_miss | 3 |
| n/a | 26 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-001 | parse_loss | Which Act does the agreement for sale define as the 'Act'? |  |
| ag-003 | parse_loss | Which Rules does the agreement mean when it says 'Rules'? |  |
| ag-004 | retrieval_miss | Which section of the Act must the promoter comply with before changing the approved plans? |  |
| ag-009 | parse_loss | At what rate are carpet-area monetary adjustments made? |  |
| ag-010 | parse_loss | Is the total price in the agreement escalation-free? |  |
| ag-012 | parse_loss | Where is the allottee's payment plan set out? |  |
| ag-015 | parse_loss | If force majeure makes the project impossible, within how many days must the promoter refund the allottee? |  |
| ag-019 | parse_loss | If the allottee cancels without any fault of the promoter, what can the promoter keep and when is the rest returned? |  |
| ag-020 | parse_loss | Absent a local law, within how many days must the promoter hand over documents and plans to the association under the agreement? |  |
| ag-027 | parse_loss | When the promoter cancels an allotment for the allottee's default, what is deducted from the refund? |  |
| ag-028 | parse_loss | According to the agreement for sale, within how many years of possession must a structural defect be reported to the promoter? |  |
| ag-030 | retrieval_miss | Who pays for maintaining essential services before the association of allottees takes over? |  |
| ag-035 | parse_loss | Within how many days must the allottee sign and return the agreement after receiving it? |  |
| ag-038 | ranking_miss | How is an allottee's proportionate share of common payments calculated? |  |
| ag-040 | parse_loss | With joint allottees, to whom does the promoter send communications? |  |
| ag-042 | ranking_miss | Which payment instruments can the allottee use? |  |
| ag-043 | parse_loss | Which laws must an allottee living outside India comply with for payments? |  |
| ag-044 | parse_loss | In whose name does the promoter issue payment receipts when a third party pays? |  |
| ag-045 | parse_loss | Does an earlier allotment letter limit the allottee's rights under the agreement for sale? |  |
| ag-047 | parse_loss | In the payment plan, what share of the balance amount is due at the time of foundation? |  |
| ag-051 | parse_loss | How is the 'BALANCE AMOUNT' defined in the payment plan? |  |
| ag-054 | parse_loss | What mortar ratio is used for brick work in a 10 inch wall? |  |
| ag-055 | parse_loss | How high is the ceramic tile dado in the bathrooms? |  |
| act-008 | parse_loss | What does 'day' mean in the Act? |  |
| act-009 | parse_loss | Is standing timber 'immovable property' under the Act? |  |
| act-010 | retrieval_miss | How is the interest rate an allottee pays on default related to the rate the promoter pays? |  |
| act-014 | parse_loss | Up to how many apartments can a project have and still not need registration? |  |
| act-016 | parse_loss | How is a project developed in phases treated for registration? |  |
| act-018 | parse_loss | Who must certify withdrawals from the project's separate account? |  |
| act-019 | parse_loss | Within how many months after each financial year must the promoter's accounts be audited? |  |
| act-020 | parse_loss | Within how many days must the Authority grant or reject a registration application? |  |
| act-029 | parse_loss | What must every advertisement or prospectus of a registered project mention? |  |
| act-032 | parse_loss | Whose consent does the promoter need to alter the sanctioned plans for common areas? |  |
| act-033 | parse_loss | For consent purposes, how is someone who booked several apartments counted? |  |
| act-034 | retrieval_miss | Under the Act, within what period after possession can an allottee report structural defects? |  |
| act-036 | parse_loss | Does a permitted transfer to a new promoter extend the time to complete the project? |  |
| act-040 | parse_loss | Under section 17, within how many days must documents and plans be handed to the association absent a local law? |  |
| act-041 | parse_loss | What does section 18 entitle an allottee to if they withdraw after the promoter fails to deliver? |  |
| act-043 | parse_loss | Must allottees take part in forming an association of allottees? |  |
| act-045 | parse_loss | Apart from the Chairperson, what is the minimum number of whole-time Members of the Authority? |  |
| act-047 | parse_loss | What is the term of office of the Authority's Chairperson and Members? |  |
| act-049 | ranking_miss | How much notice must a Member give to resign from the Authority? |  |
| act-050 | parse_loss | Within how many days should the Authority dispose of questions before it? |  |
| act-059 | parse_loss | Up to what age can a former High Court judge serve as Chairperson of the Appellate Tribunal? |  |
| act-067 | retrieval_miss | Who can be appointed as an adjudicating officer? |  |
| act-068 | parse_loss | Within how many days should the adjudicating officer decide a compensation application? |  |
| act-071 | parse_loss | What does a 'commencement certificate' allow? |  |
| mh-001 | parse_loss | Do the agreement for sale and the RERA Act agree on the defect liability period, and what is it? |  |
| mh-002 | parse_loss | Absent local law, after which certificate must documents and plans be handed to the association under the Act, and under the agreement? |  |
| mh-003 | parse_loss | The agreement says delay interest is paid 'at the rate prescribed in the Rules'. Which Rules are those? |  |
| mh-004 | retrieval_miss | Who settles disputes under the agreement for sale, and who is eligible to be appointed to that role under the Act? |  |
| mh-006 | retrieval_miss | Does the agreement's list of force majeure events match the Act's definition? |  |
| mh-008 | parse_loss | Do the payment plan instalments from foundation to possession add up to the whole balance amount? |  |
| mh-009 | parse_loss | Who certifies the promoter's withdrawals from the separate account, and how often must those accounts be audited? |  |
| fu-006 | retrieval_miss | What is the deadline for that? |  |
