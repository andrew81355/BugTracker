import pytest

import bug_detector as detector



def test_read_python_file():
    read = detector.read_python_file
    assert read("test.PY", b"\xef\xbb\xbfpass") == "pass"
    invalid = [
        ("other.txt", b"pass"),
        ("empty.py", b"  "),
        ("binary.py", b"\x00"),
        ("encoding.py", b"\xff"),
        ("large.py", b"x" * (detector.MAX_BYTES + 1)),
    ]
    for name, data in invalid:
        with pytest.raises(ValueError):
            read(name, data)


def test_ruff_findings():
    messages = detector.run_ruff("import os\nprint(missing)") 
    issues = detector.parse_ruff(messages, "test.py")
    assert issues[0]["title"] == "F401"
    assert issues[0]["suggested_fix"] 
    assert issues[1]["title"] == "F821" 
    assert issues[1]["line_number"] == 2
    assert issues[1]["file_name"] == "test.py" 
    assert detector.run_ruff("if :")


def test_no_execution(tmp_path):
    target = tmp_path / "marker.txt"
    code = f"from pathlib import Path\nPath({str(target)!r}).touch()"
    assert detector.run_ruff(code) == []
    assert not target.exists()