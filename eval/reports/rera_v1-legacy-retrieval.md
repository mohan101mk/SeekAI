# Eval report: rera_v1 · legacy-retrieval

2026-12-15 17:18 · retrieval-only · 175 questions (all: 149 answerable, 26 must-refuse) · corpus `rera-v1`

**Pipeline:** name=legacy, parser=basic, ocr=off, chunker=sentence, chunk_tokens=512, retrieval=dense, top_k=3, similarity_cutoff=0.4, router=False, generation=text, verify=False, abstain=cutoff, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `none (retrieval only)`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 38 | None | None | 2.54 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 94 | None | None | 3.74 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| evidence_recall@context (what the LLM saw) | **36.2%** | 28.2% – 44.3% |
| evidence_recall@10 | **45.0%** | 36.9% – 53.0% |
| MRR@10 | **31.4%** | 24.7% – 38.1% |

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 76 | 28 | 36.8% |
| false_premise | 8 | 8 | 100.0% |
| follow_up | 6 | 3 | 50.0% |
| multi_hop | 9 | 2 | 22.2% |
| numeric | 41 | 8 | 19.5% |
| table | 17 | 13 | 76.5% |
| unanswerable_near_miss | 12 | 12 | 100.0% |
| unanswerable_offtopic | 6 | 6 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 8 | 3 | 37.5% |
| narrative | 86 | 41 | 47.7% |
| numeric | 61 | 21 | 34.4% |
| table | 20 | 15 | 75.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 54 |
| parse_loss | 81 |
| retrieval_miss | 1 |
| ranking_miss | 13 |
| n/a | 26 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-005 | ranking_miss | Where in the Act are the 'Common Areas' referred to in the agreement described? |  |
| ag-010 | ranking_miss | Is the total price in the agreement escalation-free? |  |
| ag-012 | ranking_miss | Where is the allottee's payment plan set out? |  |
| ag-013 | ranking_miss | Can a rebate for early payment be withdrawn once the promoter has granted it? |  |
| ag-014 | ranking_miss | Within what period must the allottee take possession after the promoter offers it? |  |
| ag-022 | ranking_miss | If possession is delayed and the allottee does not withdraw, what does the promoter owe? |  |
| ag-035 | ranking_miss | Within how many days must the allottee sign and return the agreement after receiving it? |  |
| ag-036 | ranking_miss | If the allottee never signs the agreement despite a notice, what happens to the money already deposited? |  |
| ag-039 | ranking_miss | How must notices between the allottee and the promoter be sent? |  |
| ag-046 | ranking_miss | What is the land area of the project in Schedule A? |  |
| ag-049 | ranking_miss | What percentage of the balance amount is payable at the time of possession? |  |
| ag-056 | ranking_miss | What kitchen platform is specified? |  |
| ag-057 | ranking_miss | What windows are provided in the apartment? |  |
| act-001 | parse_loss | On what date did the RERA Act receive the President's assent? |  |
| act-002 | parse_loss | What is the Act number of the Real Estate (Regulation and Development) Act? |  |
| act-003 | parse_loss | Which State did the Act originally not extend to? |  |
| act-004 | parse_loss | How does the Act define 'carpet area'? |  |
| act-005 | parse_loss | Does carpet area include the area under internal partition walls? |  |
| act-006 | parse_loss | How does the Act define a 'garage'? |  |
| act-007 | parse_loss | Who is included in 'family' under the Act? |  |
| act-008 | parse_loss | What does 'day' mean in the Act? |  |
| act-009 | parse_loss | Is standing timber 'immovable property' under the Act? |  |
| act-010 | parse_loss | How is the interest rate an allottee pays on default related to the rate the promoter pays? |  |
| act-011 | parse_loss | Who counts as an 'engineer' under the Act? |  |
| act-012 | parse_loss | Name some works included in 'external development works'. |  |
| act-013 | parse_loss | Up to what land area is a project exempt from RERA registration? |  |
| act-014 | parse_loss | Up to how many apartments can a project have and still not need registration? |  |
| act-015 | parse_loss | Within what period did promoters of ongoing projects have to apply for registration? |  |
| act-016 | parse_loss | How is a project developed in phases treated for registration? |  |
| act-017 | parse_loss | What share of the money collected from allottees must be deposited in a separate bank account? |  |
| act-018 | parse_loss | Who must certify withdrawals from the project's separate account? |  |
| act-019 | parse_loss | Within how many months after each financial year must the promoter's accounts be audited? |  |
| act-020 | parse_loss | Within how many days must the Authority grant or reject a registration application? |  |
| act-021 | parse_loss | What happens if the Authority neither grants nor rejects a registration application in time? |  |
| act-022 | parse_loss | For how long in aggregate can the Authority extend a registration without promoter default? |  |
| act-023 | parse_loss | How much written notice must the Authority give before revoking a registration? |  |
| act-024 | parse_loss | What happens to the project bank account when a registration is revoked? |  |
| act-025 | parse_loss | After a registration is revoked, who has the first right of refusal to finish the remaining works? |  |
| act-026 | parse_loss | Does a real estate agent need a separate registration for every project in a State? |  |
| act-027 | parse_loss | What must a registered real estate agent quote in every sale they facilitate? |  |
| act-028 | parse_loss | How often must the promoter update the list of apartments booked on the Authority's website? |  |
| act-029 | parse_loss | What must every advertisement or prospectus of a registered project mention? |  |
| act-030 | parse_loss | In the absence of local laws, within what time must the association of allottees be formed? |  |
| act-031 | parse_loss | What is the most a promoter can take as advance before a registered agreement for sale? |  |
| act-032 | parse_loss | Whose consent does the promoter need to alter the sanctioned plans for common areas? |  |
| act-033 | parse_loss | For consent purposes, how is someone who booked several apartments counted? |  |
| act-034 | parse_loss | Under the Act, within what period after possession can an allottee report structural defects? |  |
| act-035 | parse_loss | Can a promoter transfer majority rights in a project to a third party on its own? |  |
| act-036 | parse_loss | Does a permitted transfer to a new promoter extend the time to complete the project? |  |
| act-037 | parse_loss | Which insurances must the promoter obtain? |  |
| act-038 | parse_loss | When is the insurance transferred to the allottee? |  |
| act-039 | parse_loss | Under the Act, in the absence of local law, how soon after the occupancy certificate must the conveyance deed be executed? |  |
| act-040 | parse_loss | Under section 17, within how many days must documents and plans be handed to the association absent a local law? |  |
| act-041 | parse_loss | What does section 18 entitle an allottee to if they withdraw after the promoter fails to deliver? |  |
| act-042 | parse_loss | Within how many months of the occupancy certificate must an allottee take physical possession? |  |
| act-043 | parse_loss | Must allottees take part in forming an association of allottees? |  |
| act-044 | parse_loss | Within what time after the Act came into force must the Real Estate Regulatory Authority be established? |  |
| act-045 | parse_loss | Apart from the Chairperson, what is the minimum number of whole-time Members of the Authority? |  |
| act-046 | parse_loss | How many years of experience must the Chairperson of the Authority have? |  |
| act-047 | parse_loss | What is the term of office of the Authority's Chairperson and Members? |  |
| act-048 | parse_loss | Can the Chairperson of the Authority be re-appointed? |  |
| act-049 | parse_loss | How much notice must a Member give to resign from the Authority? |  |
| act-050 | parse_loss | Within how many days should the Authority dispose of questions before it? |  |
| act-051 | parse_loss | Who has the casting vote at an Authority meeting when votes are tied? |  |
| act-052 | parse_loss | Who can file a complaint with the Authority or the adjudicating officer? |  |
| act-053 | parse_loss | Who chairs the Central Advisory Council? |  |
| act-054 | parse_loss | How many State Government representatives sit on the Central Advisory Council? |  |
| act-055 | parse_loss | At most how many members represent industry, consumers and others on the Central Advisory Council? |  |
| act-056 | parse_loss | What minimum share of the penalty must a promoter deposit before its appeal is heard by the Appellate Tribunal? |  |
| act-057 | parse_loss | Within how many days must an appeal to the Appellate Tribunal be filed? |  |
| act-058 | parse_loss | What is the minimum composition of each bench of the Appellate Tribunal? |  |
| act-059 | parse_loss | Up to what age can a former High Court judge serve as Chairperson of the Appellate Tribunal? |  |
| act-060 | parse_loss | Within how many days can a party appeal to the High Court against an Appellate Tribunal order? |  |
| act-061 | parse_loss | What is the maximum penalty for a promoter who contravenes section 3 (registration)? |  |
| act-062 | parse_loss | What maximum imprisonment can a promoter face for continuing to violate section 3? |  |
| act-063 | parse_loss | What is the maximum penalty for a promoter who gives false information in the registration application? |  |
| act-064 | parse_loss | What daily penalty applies to a real estate agent who contravenes section 9 or 10? |  |
| act-065 | parse_loss | What is the cumulative limit on the penalty for an allottee who ignores the Authority's orders? |  |
| act-066 | parse_loss | Compensation under which sections is adjudged by the adjudicating officer? |  |
| act-067 | parse_loss | Who can be appointed as an adjudicating officer? |  |
| act-068 | parse_loss | Within how many days should the adjudicating officer decide a compensation application? |  |
| act-069 | parse_loss | Can a complaint pending before a Consumer Forum be moved to the adjudicating officer? |  |
| act-070 | parse_loss | What does a 'completion certificate' certify? |  |
| act-071 | parse_loss | What does a 'commencement certificate' allow? |  |
| act-072 | parse_loss | Can a promoter advertise or sell plots in a project before registering it? |  |
| mh-001 | parse_loss | Do the agreement for sale and the RERA Act agree on the defect liability period, and what is it? |  |
| mh-002 | parse_loss | Absent local law, after which certificate must documents and plans be handed to the association under the Act, and under the agreement? |  |
| mh-003 | retrieval_miss | The agreement says delay interest is paid 'at the rate prescribed in the Rules'. Which Rules are those? |  |
| mh-004 | parse_loss | Who settles disputes under the agreement for sale, and who is eligible to be appointed to that role under the Act? |  |
| mh-005 | parse_loss | If a promoter advertised this project without registering it, what is the maximum penalty under the Act? |  |
| mh-006 | parse_loss | Does the agreement's list of force majeure events match the Act's definition? |  |
| mh-009 | parse_loss | Who certifies the promoter's withdrawals from the separate account, and how often must those accounts be audited? |  |
| fu-003 | parse_loss | What about the Members? |  |
| fu-004 | parse_loss | And if they keep violating it? |  |
| fu-006 | parse_loss | What is the deadline for that? |  |
