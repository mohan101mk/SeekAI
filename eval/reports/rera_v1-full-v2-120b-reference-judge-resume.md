# Groq evaluation progress and resume

The live process stopped after **100/175** questions when Groq returned a daily quota limit for GPT-OSS 120B. The provider reported a 24-hour reset interval. The [partial report](rera_v1-full-v2-120b-reference-judge.md) and [per-question results](rera_v1-full-v2-120b-reference-judge.json) are saved. The completion cache remains under `.cache/llm/`.

## Run configuration

- Generation: `openai/gpt-oss-120b`
- Critic: `openai/gpt-oss-safeguard-20b`
- Reference judge: `openai/gpt-oss-20b`
- Pipeline: v2, layout parsing, section chunks (350 tokens), hybrid retrieval, top 4 plus routing, similarity cut-off 0.4, verification and confidence-based abstention.
- Completed IDs: ag-001 through ag-062 and act-001 through act-038 (the JSON contains each exact ID).
- Remaining IDs (75): act-039, act-040, act-041, act-042, act-043, act-044, act-045, act-046, act-047, act-048, act-049, act-050, act-051, act-052, act-053, act-054, act-055, act-056, act-057, act-058, act-059, act-060, act-061, act-062, act-063, act-064, act-065, act-066, act-067, act-068, act-069, act-070, act-071, act-072, mh-001, mh-002, mh-003, mh-004, mh-005, mh-006, mh-007, mh-008, mh-009, fu-001, fu-002, fu-003, fu-004, fu-005, fu-006, off-001, off-002, off-003, off-004, off-005, off-006, nm-001, nm-002, nm-003, nm-004, nm-005, nm-006, nm-007, nm-008, nm-009, nm-010, nm-011, nm-012, fp-001, fp-002, fp-003, fp-004, fp-005, fp-006, fp-007, fp-008.

## Resume after quota reset

Run only the remaining IDs using the same configuration and a separate output label, preserving the first report.

```bash
venv/bin/python eval.py --golden eval/golden/rera_v1.json --pipeline v2 --llm-model openai/gpt-oss-120b --judge-model openai/gpt-oss-20b --label full-v2-120b-reference-judge-part2 --ids act-039,act-040,act-041,act-042,act-043,act-044,act-045,act-046,act-047,act-048,act-049,act-050,act-051,act-052,act-053,act-054,act-055,act-056,act-057,act-058,act-059,act-060,act-061,act-062,act-063,act-064,act-065,act-066,act-067,act-068,act-069,act-070,act-071,act-072,mh-001,mh-002,mh-003,mh-004,mh-005,mh-006,mh-007,mh-008,mh-009,fu-001,fu-002,fu-003,fu-004,fu-005,fu-006,off-001,off-002,off-003,off-004,off-005,off-006,nm-001,nm-002,nm-003,nm-004,nm-005,nm-006,nm-007,nm-008,nm-009,nm-010,nm-011,nm-012,fp-001,fp-002,fp-003,fp-004,fp-005,fp-006,fp-007,fp-008
```

Combine the two sets of per-question rows by ID and recompute metrics over all 175 questions before publishing a full result. Preserve the original 100-row report and the completion cache.

## Partial comparison

The completed first 100 cases are all answerable. Correct answers: 84/100, selective accuracy: 84/93 (90.3%), context recall: 95/100, and coverage: 93/100. Abstention against unanswerable questions remains unmeasured.

On the 19 completed questions shared with the earlier GPT-OSS 120B held-out run, correctness is 16/19 in both runs. The earlier post-hoc replay scored 17/19. Context recall is 18/19 versus 17/19 previously. The old reports used term/number scoring; the current run uses the reference judge, so the correctness figures have different scoring criteria.
