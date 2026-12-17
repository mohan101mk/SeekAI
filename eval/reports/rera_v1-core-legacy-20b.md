# Eval report: rera_v1 · legacy-20b

2026-12-15 17:22 · end-to-end · 40 questions (core: 30 answerable, 10 must-refuse) · corpus `rera-v1`

**Pipeline:** name=legacy, parser=basic, ocr=off, chunker=sentence, chunk_tokens=512, retrieval=dense, top_k=3, similarity_cutoff=0.4, router=False, generation=text, verify=False, abstain=cutoff, abstain_threshold=0.5

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `openai/gpt-oss-20b`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 38 | None | None | 2.47 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 94 | None | None | 4.74 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| overall_ok (every question) | **55.0%** | 40.0% – 70.0% |
| answer_accuracy (answerable) | **43.3%** | 26.7% – 60.1% |
| evidence_recall@context (what the LLM saw) | **40.0%** | 23.3% – 56.7% |
| evidence_recall@10 | **46.7%** | 30.0% – 63.3% |
| MRR@10 | **34.5%** | 19.4% – 50.0% |
| false_refusal_rate | **46.7%** | 28.6% – 64.5% |
| abstention_recall (refused or corrected | should refuse) | **90.0%** | 66.7% – 100.0% |
| abstention_precision (should refuse | refused) | **36.4%** | 16.7% – 57.1% |
| selective_accuracy (right | answered) | **77.8%** | 57.1% – 94.7% |
| coverage (answered / all) | **45.0%** | 30.0% – 60.0% |

## Latency (ms)

| Stage | n | p50 | p95 |
|---|---|---|---|
| condense | 3 | 566 | 1549 |
| retrieval | 40 | 56 | 169 |
| generation | 40 | 8780 | 11127 |
| total | 40 | 8861 | 11337 |

Approx. tokens per query (median, chars/4): in 1415, out 10.

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 10 | 4 | 40.0% |
| false_premise | 3 | 2 | 66.7% |
| follow_up | 3 | 2 | 66.7% |
| multi_hop | 4 | 1 | 25.0% |
| numeric | 11 | 4 | 36.4% |
| table | 2 | 2 | 100.0% |
| unanswerable_near_miss | 5 | 5 | 100.0% |
| unanswerable_offtopic | 2 | 2 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 5 | 2 | 40.0% |
| narrative | 17 | 9 | 52.9% |
| numeric | 15 | 8 | 53.3% |
| table | 3 | 3 | 100.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 22 |
| parse_loss | 16 |
| ranking_miss | 1 |
| abstention_failure | 1 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-036 | ranking_miss | If the allottee never signs the agreement despite a notice, what happens to the money already deposited? | I cannot find the answer in your document. |
| act-001 | parse_loss | On what date did the RERA Act receive the President's assent? | I cannot find the answer in your document. |
| act-004 | parse_loss | How does the Act define 'carpet area'? | I cannot find the answer in your document. |
| act-013 | parse_loss | Up to what land area is a project exempt from RERA registration? | I cannot find the answer in your document. |
| act-017 | parse_loss | What share of the money collected from allottees must be deposited in a separate bank account? | I cannot find the answer in your document. |
| act-020 | parse_loss | Within how many days must the Authority grant or reject a registration application? | I cannot find the answer in your document. |
| act-031 | parse_loss | What is the most a promoter can take as advance before a registered agreement for sale? | I cannot find the answer in your document. |
| act-032 | parse_loss | Whose consent does the promoter need to alter the sanctioned plans for common areas? | - The promoter needs the **Allottee’s** written consent to alter the sanctioned plans for common areas.     *(Source: proforma‑agreement‑for |
| act-041 | parse_loss | What does section 18 entitle an allottee to if they withdraw after the promoter fails to deliver? | I cannot find the answer in your document. |
| act-052 | parse_loss | Who can file a complaint with the Authority or the adjudicating officer? | I cannot find the answer in your document. |
| act-056 | parse_loss | What minimum share of the penalty must a promoter deposit before its appeal is heard by the Appellate Tribunal? | I cannot find the answer in your document. |
| act-061 | parse_loss | What is the maximum penalty for a promoter who contravenes section 3 (registration)? | I cannot find the answer in your document. |
| act-064 | parse_loss | What daily penalty applies to a real estate agent who contravenes section 9 or 10? | I cannot find the answer in your document. |
| mh-001 | parse_loss | Do the agreement for sale and the RERA Act agree on the defect liability period, and what is it? | I cannot find the answer in your document. |
| mh-002 | parse_loss | Absent local law, after which certificate must documents and plans be handed to the association under the Act, and under the agreement? | - **Under the Act** – The promoter must hand over the necessary documents and plans (including common‑area plans) to the association of allo |
| mh-004 | parse_loss | Who settles disputes under the agreement for sale, and who is eligible to be appointed to that role under the Act? | - **Dispute settlement**: Disputes are to be settled through the **adjudicating officer appointed under the Act**.   - **Eligibility for the |
| fu-003 | parse_loss | What about the Members? | I cannot find the answer in your document. |
| fp-001 | abstention_failure | Why does the agreement let the promoter charge tax increases that arise after the scheduled completion date? | - The agreement states that the total price is “escalation‑free” **except** for increases that arise **after the scheduled completion date** |
