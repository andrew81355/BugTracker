import json
import subprocess
MAX_BYTES = 100 * 1024


#check name and bytes of file
def read_python_file(name, data):
    if not name.lower().endswith(".py"):
        raise ValueError("Choose a .py file.")
    if len(data) > MAX_BYTES:
        raise ValueError("The file must be <100 Kb .")
    try:
        code = data.decode("utf-8-sig") 
    except UnicodeDecodeError:
        raise ValueError("Save the file as UTF-8.") from None
    if not code.strip() or "\x00" in code:
        raise ValueError("Choose a non-empty Python text file.")
    return code
def run_ruff(code):
    try:
        from ruff import find_ruff_bin
        ruff = find_ruff_bin()
    except (ImportError, FileNotFoundError):
        raise RuntimeError("Ruff is missing. Install it with python -m pip install ruff.") from None
    command = [
        ruff, "check",
        "--isolated", "--no-cache",
        "--select", "E9,F,B",
        "--output-format", "json", "-",
    ]
    try:
        result = subprocess.run(
            command,
            input=code,
            encoding="utf-8",
            capture_output=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise RuntimeError("Ruff could not start or timed out.") from None 
    if result.returncode not in (0, 1) or not result.stdout.strip():
        raise RuntimeError("Ruff failed. Check the installation.")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        raise RuntimeError("Ruff returned invalid JSON.") from None
def parse_ruff(results, file_name):
    issues = []
    for item in results:
        location = item["location"]
        issue = {
            "source": "Ruff",
            "title": item["code"],
            "description": item["message"],
            "line_number": location["row"],
            "file_name": file_name,
            "severity": "Unrated",
            "category": "Other",
        }
        if item.get("fix"):
            issue["suggested_fix"] = item["fix"]["message"]
        issues.append(issue)
    return issues