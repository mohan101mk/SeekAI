import json
import importlib.util
import os
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "eval"))
import gate  # noqa: E402


def write(tmp_path, recall, parse_loss):
    report = tmp_path / "r.json"
    report.write_text(json.dumps({"summary": {
        "metrics": {"evidence_recall@10": {"value": recall, "ci95": [recall, recall]}},
        "failures": {"parse_loss": parse_loss},
    }}))
    floors = tmp_path / "f.json"
    floors.write_text(json.dumps({"floors": {"evidence_recall@10": 0.9}, "max_failures": {"parse_loss": 2}}))
    return str(report), str(floors)


def test_gate_passes_above_floor(tmp_path):
    assert gate.main(*write(tmp_path, 0.95, 0)) == 0


def test_gate_fails_on_regression(tmp_path):
    assert gate.main(*write(tmp_path, 0.85, 0)) == 1
    assert gate.main(*write(tmp_path, 0.95, 10)) == 1


def test_gate_fails_on_question_errors_even_if_metrics_pass(tmp_path):
    report, floors = write(tmp_path, 1.0, 0)
    data = json.loads(Path(report).read_text())
    data["summary"]["failures"]["error"] = 170
    Path(report).write_text(json.dumps(data))
    assert gate.main(report, floors) == 1


def test_gate_rejects_incomplete_or_wrong_size_report(tmp_path):
    report, floors = map(Path, write(tmp_path, 1.0, 0))
    config = json.loads(floors.read_text())
    config["expected"] = {"n_questions": 175}
    floors.write_text(json.dumps(config))
    data = json.loads(report.read_text())
    data["summary"]["n_questions"] = 5
    report.write_text(json.dumps(data))
    assert gate.main(str(report), str(floors)) == 1
    data["summary"].update(n_questions=175, incomplete="quota exceeded")
    report.write_text(json.dumps(data))
    assert gate.main(str(report), str(floors)) == 1
    del data["summary"]["incomplete"]
    data["rows"] = [{"failure": "ok"}] * 5
    report.write_text(json.dumps(data))
    assert gate.main(str(report), str(floors)) == 1


def test_eval_errors_count_against_retrieval_metrics():
    spec = importlib.util.spec_from_file_location("evaluation", Path(__file__).resolve().parents[1] / "eval.py")
    evaluation = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(evaluation)
    from seekai.config import V2

    rows = [
        {"id": "1", "answerable": True, "category": "fact", "failure": "ok",
         "evidence_in_context": True, "evidence_in_topn": True, "rr": 1.0},
        {"id": "2", "answerable": True, "category": "fact", "failure": "error",
         "evidence_in_context": False, "evidence_in_topn": False, "rr": 0.0},
    ]
    args = SimpleNamespace(retrieval_only=True, diag_k=10, core=False, holdout=None)
    report = evaluation.summarize(rows, {}, {"name": "test"}, {"name": "test"}, args,
                                  SimpleNamespace(EMBED_MODEL="test"), V2, "test", None)
    assert report["n_answerable"] == 2
    assert report["metrics"]["evidence_recall@10"]["value"] == 0.5
