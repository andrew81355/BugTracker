import argparse
import json 
from time import perf_counter
import ai_analysis as ai
import bug_detector as detector

CODE_CASES = [
    ("print(missing)", ["F821"], "Undefined name on line 1. Define it before use."),
    ("def mean(xs):\n    return sum(xs) / len(xs)", [], "Empty input divides by zero on line 2. Guard empty input."),
    ("def square(x: int):\n    return x * x", [], "Control: no expected issue for an integer."),
]

SAVED = [
    {"id": 1, "title": "Login error", "description": "All users see 500 after login."},
    {"id": 2, "title": "Search typo", "description": "Search label has an extra letter."},
]

TEXT_CASES = [
    ("Saving a document deletes all stored documents for every customer.", "Critical", []),
    ("Login returns 500 for all users. There is no workaround.", "High", [1]),
    ("CSV export fails for large files. Exporting smaller batches works.", "Medium", []),
    ("Search label has an extra letter. Search works normally.", "Low", [2]),
]



def evaluate_code(use_gemini):
    for code, expected, review in CODE_CASES:
        start = perf_counter()
        issues = detector.parse_ruff(detector.run_ruff(code), "example.py")
        seconds = perf_counter() - start
        actual = [issue["title"] for issue in issues]
        print(f"\n{code}\nReview: {review}")
        print(f"Ruff: {actual}, expected {expected}, {seconds:.3f} s")
        if actual != expected:
            raise RuntimeError("Unexpected Ruff result.")
        if use_gemini:
            start = perf_counter()
            reviews, findings = ai.analyze_code(code, "example.py", issues)
            print(f"Gemini: {perf_counter() - start:.3f} s")
            print(json.dumps({"reviews": reviews, "findings": findings}, indent=2))

def evaluate_descriptions():
    for text, severity, duplicates in TEXT_CASES:
        start = perf_counter()
        report = ai.analyze_bug(text, SAVED)
        seconds = perf_counter() - start
        matches = sorted(item["id"] for item in report.get("similar", []))
        print(f"\n{text}\nGemini: {seconds:.3f} s")
        print(f"Severity: {report['severity']}, expected {severity}")
        print(f"Duplicates: {matches}, expected {duplicates}")
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gemini", action="store_true", help="Send 7 synthetic cases to Google Gemini using API quota.")
    options = parser.parse_args()
    try:
        evaluate_code(options.gemini)
        if options.gemini:
            evaluate_descriptions()
    except (ValueError, RuntimeError) as error:
        raise SystemExit(str(error)) from None