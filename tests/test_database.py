import pytest 

import database as db 


@pytest.fixture
def database(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")  
    db.create_database()
    return db


def example_bug():
    return {
        "title": "Login error",
        "description": "Can't log in", 
        "severity": "High",
        "category": "Authentication",
        "source": "Gemini",
    }


def test_save_and_read(database):
    assert database.get_all_bugs() == [] 
    bug = example_bug()
    bug["steps"] = "Open login form"
    number = database.save_bug(bug)
    database.create_database() 
    saved = database.get_all_bugs()[0]
    assert saved["id"] == number 
    assert saved["status"] == "Open"
    for field, value in bug.items(): 
        assert saved[field] == value 


def test_manage_reports(database):
    number = database.save_bug(example_bug()) 
    assert database.update_status(number, "Resolved")
    assert not database.get_open_bugs() 
    bugs = database.get_all_bugs()
    assert database.search_bugs(bugs, "LOG", "High", "Authentication", "Resolved") == bugs
    assert not database.search_bugs(bugs, "", "Low", "All", "All") 
    with pytest.raises(ValueError):
        database.update_status(number, "Invalid")
    assert database.update_status(number, "Open")
    assert database.delete_bug(number)
    assert not database.get_all_bugs()


def test_priorities_are_atomic(database):
    first = database.save_bug(example_bug()) 
    second = database.save_bug(example_bug())
    ranking = [{"id": first, "reason": "Blocked"}, {"id": second, "reason": "Workaround"}]
    database.update_priorities(ranking, [first, second])  
    before = database.get_open_bugs()
    assert [bug["priority"] for bug in before] == [1, 2] 
    with pytest.raises(ValueError):
        database.update_priorities([ranking[1], {"id": 99, "reason": "Missing"}], [second, 99]) 
    assert database.get_open_bugs() == before
    database.update_status(first, "Resolved")
    assert database.get_open_bugs()[0]["priority"] is None