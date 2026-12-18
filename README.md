# BugTracker

A Streamlit application for linting Python files using Ruff. Reports and their statuses are stored locally in SQLite.

## Running on Windows

In the project folder, run the following commands in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

For subsequent runs, you only need the last command.

## Gemini (Optional)

For code analysis, error descriptions, and prioritization, set `GEMINI_API_KEY` in a `.env`
