from unittest.mock import Mock
import pytest
from streamlit.testing.v1 import AppTest  

import ai_analysis as ai
import database as db  


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(ai, "ENV_FILE", tmp_path / ".env")
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db") 
    monkeypatch.delenv("GEMINI_API_KEY", raising=False) 
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False) 
    return AppTest.from_file("../app.py", default_timeout=15).run()

def click(app, label):
    for button in app.button:
        if button.label == label:
            return button.click().run()
    pytest.fail(f"Missing button: {label}") 


def test_scan_and_manage(app):
    app.file_uploader[0].upload("test.py", b"print(missing)").run()
    click(app, "Scan Code")
    assert app.dataframe[0].value.iloc[0]["title"] == "F821"
    click(app, "Analyze with Gemini")
    assert "GEMINI_API_KEY" in app.error[0].value
    click(app, "Save Ruff finding") 
    assert len(db.get_all_bugs()) == 1
    app.file_uploader[0].clear().upload("test.py", b"pass").run() 
    assert not app.dataframe
    app.sidebar.radio[0].set_value("Bug reports").run()
    click(app, "Mark as Resolved")
    assert [item.value for item in app.metric] == ["1", "0", "1"]
    click(app, "Mark as Open")
    assert db.get_open_bugs()
    app.checkbox[0].check().run()
    click(app, "Delete bug report")
    assert not db.get_all_bugs() and not app.exception 


def test_description_changes(app, monkeypatch):
    report = {
        "title": "Login error",
        "description": "Login fails",
        "severity": "High",
        "category": "Authentication",
        "explanation": "Login is blocked.",
        "possible_cause": "Unknown",
        "suggested_fix": "Check the logs.",
        "steps": "Submit login form", 
        "expected_result": "Dashboard",
        "actual_result": "Error",
        "source": "Gemini",
    }
    analyze = Mock(return_value=report)
    monkeypatch.setattr(ai, "analyze_bug", analyze)
    app.sidebar.radio[0].set_value("Bug analyzer").run()
    click(app, "Show Result")
    analyze.assert_not_called()
    app.text_area[0].set_value("Login fails").run()
    click(app, "Show Result")
    assert app.subheader[0].value == "Generated Bug Report"
    assert any("Submit login form" in field.value for field in app.text)
    click(app, "Save Bug Report") 
    analyze.assert_called_once()
    assert db.get_all_bugs()[0]["title"] == "Login error" 
    app.text_area[0].set_value("Different bug").run()
    assert not app.subheader and not app.exception 