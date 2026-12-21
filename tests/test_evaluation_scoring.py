import importlib.util
import json
from pathlib import Path

import pytest

from seekai import llm


spec = importlib.util.spec_from_file_location("evaluation_scoring", Path(__file__).resolve().parents[1] / "eval.py")
evaluation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluation)

CASE = {"id": "numeric", "category": "numeric", "question": "How many days of leave?",
        "answer": "30 days.", "numbers": [{"value": 30, "tolerance": 0}], "must_include": ["days"],
        "evidence": [{"quote": "Employees receive 30 days of leave."}]}


def test_numeric_diagnostic_rejects_denied_figures_extra_values_and_citations():
    assert evaluation.answer_ok(CASE, "30 days.") == (True, True)
    assert not evaluation.answer_ok(CASE, "There is no 30 days entitlement; the answer is 50 days.")[0]
    assert not evaluation.answer_ok(CASE, "50 days [30]")[0]
    assert not evaluation.answer_ok(CASE, "30 or 50 days")[0]
    assert not evaluation.answer_ok({"must_include": ["paid"]}, "unpaid")[1]


def test_semantic_grade_uses_reference_and_can_reject_term_match(monkeypatch):
    def fake(messages, model, **kwargs):
        payload = json.loads(messages[-1]["content"])
        assert payload["reference_answer"] == CASE["answer"]
        assert payload["evidence"] == [CASE["evidence"][0]["quote"]]
        assert set(payload["candidates"]) == {"answer"}
        return llm.Completion(json.dumps({"verdicts": [{"id": "answer", "correct": False,
                                                        "reason": "The number applies to the wrong subject."}]}), False, 0, {})

    monkeypatch.setattr(llm, "complete", fake)
    answer = "The probation period is 30 days."
    out = evaluation.grade_case(CASE, answer, answer, False, True, "judge")
    assert out["constraint_checks"]["answer"] == {"numbers": True, "terms": True}
    assert not out["correct"] and not out["candidate_correct"]


@pytest.mark.parametrize("verdicts", [[], [{"id": "answer", "correct": "false", "reason": "wrong"}],
                                     [{"id": "answer", "correct": True, "reason": "a"}] * 2])
def test_judge_refuses_missing_malformed_or_duplicate_verdicts(monkeypatch, verdicts):
    monkeypatch.setattr(llm, "complete", lambda *a, **k: llm.Completion(json.dumps({"verdicts": verdicts}), False, 0, {}))
    with pytest.raises(ValueError):
        evaluation.judge_answers(CASE, {"answer": "30 days"}, "judge")


def test_false_premise_requires_reference_based_correction(monkeypatch):
    case = dict(CASE, category="false_premise", answer="The limit is 30 days, not 50.")
    def fake(messages, model, **kwargs):
        payload = json.loads(messages[-1]["content"])
        assert payload["false_premise"] is True
        return llm.Completion('{"verdicts":[{"id":"answer","correct":false,"reason":"Affirmed false premise"}]}', False, 0, {})
    monkeypatch.setattr(llm, "complete", fake)
    result = evaluation.grade_case(case, "50 days; 30 applies elsewhere.", "50 days; 30 applies elsewhere.", False, False, "judge")
    assert result["corrected_premise"] is False and result["candidate_correct"] is False


def test_unanswerable_topic_refusal_needs_no_model_grade(monkeypatch):
    monkeypatch.setattr(llm, "complete", lambda *a, **k: pytest.fail("Unexpected judge call"))
    case = {"category": "unanswerable_offtopic", "question": "What is the weather?"}
    assert not evaluation.grade_case(case, "I cannot answer", "", True, False, "judge")["corrected_premise"]
