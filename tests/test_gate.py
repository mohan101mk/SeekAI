import json
import os
import sys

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
