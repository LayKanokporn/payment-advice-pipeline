import json

from tests.conftest import ocr


def test_every_decision_is_logged_as_json(pipe, capsys):
    pipe.process("D1", ocr())
    pipe.process("D2", ocr(conf=0.5))
    lines = [json.loads(x) for x in capsys.readouterr().err.splitlines()]
    assert [r["status"] for r in lines] == ["POSTED", "REVIEW"]
    assert lines[1]["level"] == "WARNING" and lines[1]["doc_id"] == "D2"
