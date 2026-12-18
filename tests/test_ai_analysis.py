import json 

import httpx 
import pytest 

import ai_analysis as ai 


def assessment():
    return {
        "severity": "High",
        "category": "Logic", 
        "explanation": "The operation stops.",
        "possible_cause": "Missing check",
        "suggested_fix": "Validate input.", 
    }


@pytest.fixture
def offline(monkeypatch, tmp_path):
    monkeypatch.setattr(ai, "ENV_FILE", tmp_path / ".env")
    monkeypatch.setenv("GEMINI_API_KEY", "offline-fixture")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-flash-latest") 
    original_client = ai.genai.Client
    fake = {"calls": [], "status": 200, "answer": {}}

    def respond(request):
        fake["calls"].append(json.loads(request.content))
        if fake["status"] != 200:
            return httpx.Response(fake["status"], json={"error": {"message": "offline-fixture"}}) 
        part = {"text": json.dumps(fake["answer"])} 
        candidate = {"finishReason": "STOP", "content": {"role": "model", "parts": [part]}} 
        return httpx.Response(200, json={"candidates": [candidate]})
    def make_client(api_key, http_options):
        http_options["httpx_client"] = httpx.Client(transport=httpx.MockTransport(respond)) 
        return original_client(api_key=api_key, http_options=http_options) 

    monkeypatch.setattr(ai.genai, "Client", make_client)
    return fake


def test_reload_settings(monkeypatch, tmp_path):
    path = tmp_path / ".env"
    monkeypatch.setattr(ai, "ENV_FILE", path)
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GEMINI_MODEL"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        ai.get_settings()
    path.write_text("GEMINI_API_KEY=first-test-key", encoding="utf-8-sig")
    assert ai.get_settings() == ("first-test-key", "gemini-flash-latest")
    with pytest.raises(ValueError, match="credentials"):
        ai.check_secrets("first-test-key")
    path.write_text("GOOGLE_API_KEY=second-test-key", encoding="utf-8")
    assert ai.get_settings()[0] == "second-test-key"
    monkeypatch.setenv("GEMINI_API_KEY", "override")
    assert ai.get_settings()[0] == "override"


def test_response_validation():
    schema = ai.object_schema(ai.ANALYSIS_FIELDS)
    valid = assessment()
    assert ai.parse_response(json.dumps(valid), schema) == valid 
    for text in [None, "", "{", "{}", "[]"]:
        with pytest.raises(ValueError):
            ai.parse_response(text, schema)
    for field, value in [("severity", "Extreme"), ("category", "Fake"), ("explanation", " ")]:
        bad = assessment()
        bad[field] = value 
        with pytest.raises(ValueError):
            ai.parse_response(json.dumps(bad), schema)


def test_reject_unsafe_data(offline, monkeypatch):
    for text in [" ", "x" * 5001, "pwd=example", "SECRET_KEY='test'", "offline-fixture"]:
        with pytest.raises(ValueError):
            ai.analyze_bug(text)
    with pytest.raises(ValueError):
        ai.analyze_bug("Login", [{"id": 1, "title": "Login", "description": "password: example"}])
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        ai.analyze_bug("Login fails")
    assert not offline["calls"]


def test_api_error(offline):
    offline["status"] = 403
    with pytest.raises(ValueError, match="Gemini request failed") as error:
        ai.analyze_bug("Login fails")
    assert "offline-fixture" not in str(error.value)

def test_prepaid_balance(offline):
    offline["status"] = 402
    with pytest.raises(ValueError, match="402.*prepaid balance"):
        ai.analyze_bug("Login fails")
    assert len(offline["calls"]) == 1


def test_duplicate_candidates(offline):
    bugs = [{"id": i, "title": "Login", "description": "Fails"} for i in range(1, 10)]
    report = assessment()
    report.update(title="Login", steps="Unknown", actual_result="Error", expected_result="Unknown")
    report["similar"] = [{"id": 9, "reason": "Same failure"}]
    offline["answer"] = report
    result = ai.analyze_bug("Login fails", bugs)
    assert result["similar"] == report["similar"]
    assert len(offline["calls"]) == 1 
    payload = json.loads(offline["calls"][0]["contents"][0]["parts"][0]["text"])
    assert len(payload["candidates"]) == 5 
    report["similar"][0]["id"] = 99
    with pytest.raises(ValueError):
        ai.analyze_bug("Login fails", bugs) 


def test_code_analysis(offline):
    issue = {"description": "Unknown name", "line_number": 1}
    review = dict(assessment(), number=1)
    finding = dict(assessment(), title="Division", description="Zero", line_number=2)
    offline["answer"] = {"reviews": [review], "findings": [finding]}
    reviews, findings = ai.analyze_code("print(x)\nprint(1/0)", "test.py", [issue]) 
    assert reviews[1] == assessment() 
    assert findings[0]["source"] == "Gemini"
    with pytest.raises(ValueError):
        ai.analyze_code("print(x)", "test.py", [issue])


def test_ranking(offline):
    bug = {"title": "Bug", "description": "Failed", "severity": "Low", "category": "Other", "status": "Open"}
    bugs = [dict(bug, id=1), dict(bug, id=2)]
    first = {"id": 2, "reason": "More users affected"}
    second = {"id": 1, "reason": "Limited impact"}
    offline["answer"] = {"ranking": [first, second]}
    assert ai.prioritize_bugs(bugs) == [first, second]
    for invalid in [[first], [first, first]]:
        offline["answer"] = {"ranking": invalid}
        with pytest.raises(ValueError):
            ai.prioritize_bugs(bugs)