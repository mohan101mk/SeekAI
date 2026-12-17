# Eval report: rera_v1 · v2-ocr-forced-retrieval

2026-12-15 17:24 · retrieval-only · 175 questions (all: 149 answerable, 26 must-refuse) · corpus `rera-v1`

**Pipeline:** name=v2, parser=layout, ocr=force, chunker=section, chunk_tokens=350, retrieval=hybrid, top_k=4, similarity_cutoff=0.4, router=True, generation=claims, verify=True, abstain=calibrated, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `none (retrieval only)`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 55 | 24 | 0 | 45.26 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 95 | 39 | 0 | 94.45 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| evidence_recall@context (what the LLM saw) | **45.6%** | 36.9% – 53.7% |
| evidence_recall@10 | **50.3%** | 42.3% – 58.4% |
| MRR@10 | **41.7%** | 33.8% – 49.6% |

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 76 | 38 | 50.0% |
| false_premise | 8 | 8 | 100.0% |
| follow_up | 6 | 2 | 33.3% |
| multi_hop | 9 | 3 | 33.3% |
| numeric | 41 | 9 | 22.0% |
| table | 17 | 16 | 94.1% |
| unanswerable_near_miss | 12 | 12 | 100.0% |
| unanswerable_offtopic | 6 | 6 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 8 | 3 | 37.5% |
| narrative | 86 | 49 | 57.0% |
| numeric | 61 | 23 | 37.7% |
| table | 20 | 19 | 95.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 68 |
| parse_loss | 36 |
| chunk_split | 37 |
| retrieval_miss | 1 |
| ranking_miss | 7 |
| n/a | 26 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-003 | parse_loss | Which Rules does the agreement mean when it says 'Rules'? |  |
| ag-004 | ranking_miss | Which section of the Act must the promoter comply with before changing the approved plans? |  |
| ag-006 | parse_loss | If the final carpet area turns out smaller, within how many days must the promoter refund the excess money? |  |
| ag-009 | parse_loss | At what rate are carpet-area monetary adjustments made? |  |
| ag-011 | ranking_miss | Can an increase in taxes after the scheduled completion date be charged to the allottee? |  |
| ag-016 | parse_loss | How much advance notice must the promoter give before terminating an allotment because of force majeure? |  |
| ag-019 | parse_loss | If the allottee cancels without any fault of the promoter, what can the promoter keep and when is the rest returned? |  |
| ag-020 | parse_loss | Absent a local law, within how many days must the promoter hand over documents and plans to the association under the agreement? |  |
| ag-021 | parse_loss | Is the allottee's claim for compensation due to defective land title barred by limitation? |  |
| ag-024 | parse_loss | When is the promoter considered to be in default under the agreement? |  |
| ag-025 | parse_loss | What options does the allottee have if the promoter defaults? |  |
| ag-028 | parse_loss | According to the agreement for sale, within how many years of possession must a structural defect be reported to the promoter? |  |
| ag-029 | parse_loss | Under the agreement, how many days does the promoter have to rectify a reported defect? |  |
| ag-030 | parse_loss | Who pays for maintaining essential services before the association of allottees takes over? |  |
| ag-032 | parse_loss | Is the allottee allowed to put a signboard or neon light on the building facade? |  |
| ag-035 | parse_loss | Within how many days must the allottee sign and return the agreement after receiving it? |  |
| ag-037 | parse_loss | How can the agreement for sale be amended? |  |
| ag-039 | chunk_split | How must notices between the allottee and the promoter be sent? |  |
| ag-040 | parse_loss | With joint allottees, to whom does the promoter send communications? |  |
| ag-041 | parse_loss | How are disputes under the agreement resolved? |  |
| ag-042 | parse_loss | Which payment instruments can the allottee use? |  |
| ag-044 | parse_loss | In whose name does the promoter issue payment receipts when a third party pays? |  |
| ag-050 | retrieval_miss | What instalment is due after the brick work is completed? |  |
| act-002 | parse_loss | What is the Act number of the Real Estate (Regulation and Development) Act? |  |
| act-003 | ranking_miss | Which State did the Act originally not extend to? |  |
| act-007 | ranking_miss | Who is included in 'family' under the Act? |  |
| act-010 | ranking_miss | How is the interest rate an allottee pays on default related to the rate the promoter pays? |  |
| act-017 | ranking_miss | What share of the money collected from allottees must be deposited in a separate bank account? |  |
| act-019 | ranking_miss | Within how many months after each financial year must the promoter's accounts be audited? |  |
| act-021 | parse_loss | What happens if the Authority neither grants nor rejects a registration application in time? |  |
| act-022 | chunk_split | For how long in aggregate can the Authority extend a registration without promoter default? |  |
| act-025 | chunk_split | After a registration is revoked, who has the first right of refusal to finish the remaining works? |  |
| act-026 | chunk_split | Does a real estate agent need a separate registration for every project in a State? |  |
| act-027 | chunk_split | What must a registered real estate agent quote in every sale they facilitate? |  |
| act-028 | chunk_split | How often must the promoter update the list of apartments booked on the Authority's website? |  |
| act-029 | chunk_split | What must every advertisement or prospectus of a registered project mention? |  |
| act-030 | chunk_split | In the absence of local laws, within what time must the association of allottees be formed? |  |
| act-031 | chunk_split | What is the most a promoter can take as advance before a registered agreement for sale? |  |
| act-032 | chunk_split | Whose consent does the promoter need to alter the sanctioned plans for common areas? |  |
| act-034 | chunk_split | Under the Act, within what period after possession can an allottee report structural defects? |  |
| act-038 | parse_loss | When is the insurance transferred to the allottee? |  |
| act-039 | chunk_split | Under the Act, in the absence of local law, how soon after the occupancy certificate must the conveyance deed be executed? |  |
| act-040 | chunk_split | Under section 17, within how many days must documents and plans be handed to the association absent a local law? |  |
| act-041 | chunk_split | What does section 18 entitle an allottee to if they withdraw after the promoter fails to deliver? |  |
| act-042 | chunk_split | Within how many months of the occupancy certificate must an allottee take physical possession? |  |
| act-043 | parse_loss | Must allottees take part in forming an association of allottees? |  |
| act-044 | parse_loss | Within what time after the Act came into force must the Real Estate Regulatory Authority be established? |  |
| act-045 | chunk_split | Apart from the Chairperson, what is the minimum number of whole-time Members of the Authority? |  |
| act-046 | chunk_split | How many years of experience must the Chairperson of the Authority have? |  |
| act-047 | chunk_split | What is the term of office of the Authority's Chairperson and Members? |  |
| act-048 | chunk_split | Can the Chairperson of the Authority be re-appointed? |  |
| act-050 | chunk_split | Within how many days should the Authority dispose of questions before it? |  |
| act-051 | parse_loss | Who has the casting vote at an Authority meeting when votes are tied? |  |
| act-052 | chunk_split | Who can file a complaint with the Authority or the adjudicating officer? |  |
| act-053 | chunk_split | Who chairs the Central Advisory Council? |  |
| act-054 | chunk_split | How many State Government representatives sit on the Central Advisory Council? |  |
| act-055 | chunk_split | At most how many members represent industry, consumers and others on the Central Advisory Council? |  |
| act-056 | chunk_split | What minimum share of the penalty must a promoter deposit before its appeal is heard by the Appellate Tribunal? |  |
| act-057 | chunk_split | Within how many days must an appeal to the Appellate Tribunal be filed? |  |
| act-058 | chunk_split | What is the minimum composition of each bench of the Appellate Tribunal? |  |
| act-059 | chunk_split | Up to what age can a former High Court judge serve as Chairperson of the Appellate Tribunal? |  |
| act-060 | parse_loss | Within how many days can a party appeal to the High Court against an Appellate Tribunal order? |  |
| act-061 | chunk_split | What is the maximum penalty for a promoter who contravenes section 3 (registration)? |  |
| act-062 | chunk_split | What maximum imprisonment can a promoter face for continuing to violate section 3? |  |
| act-064 | parse_loss | What daily penalty applies to a real estate agent who contravenes section 9 or 10? |  |
| act-065 | chunk_split | What is the cumulative limit on the penalty for an allottee who ignores the Authority's orders? |  |
| act-066 | chunk_split | Compensation under which sections is adjudged by the adjudicating officer? |  |
| act-067 | chunk_split | Who can be appointed as an adjudicating officer? |  |
| act-068 | chunk_split | Within how many days should the adjudicating officer decide a compensation application? |  |
| act-069 | parse_loss | Can a complaint pending before a Consumer Forum be moved to the adjudicating officer? |  |
| act-072 | parse_loss | Can a promoter advertise or sell plots in a project before registering it? |  |
| mh-001 | parse_loss | Do the agreement for sale and the RERA Act agree on the defect liability period, and what is it? |  |
| mh-002 | parse_loss | Absent local law, after which certificate must documents and plans be handed to the association under the Act, and under the agreement? |  |
| mh-003 | parse_loss | The agreement says delay interest is paid 'at the rate prescribed in the Rules'. Which Rules are those? |  |
| mh-004 | parse_loss | Who settles disputes under the agreement for sale, and who is eligible to be appointed to that role under the Act? |  |
| mh-005 | parse_loss | If a promoter advertised this project without registering it, what is the maximum penalty under the Act? |  |
| mh-006 | parse_loss | Does the agreement's list of force majeure events match the Act's definition? |  |
| fu-002 | parse_loss | How many days does the promoter then have to fix them? |  |
| fu-003 | chunk_split | What about the Members? |  |
| fu-004 | chunk_split | And if they keep violating it? |  |
| fu-006 | chunk_split | What is the deadline for that? |  |
