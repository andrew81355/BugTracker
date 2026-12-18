# BugTracker

Приложение на Streamlit для проверки Python-файлов с помощью Ruff. Отчёты и их статусы хранятся локально в SQLite.

## Запуск в Windows

В папке проекта запустите следующие команды в PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Для повторного запуска достаточно последней команды.

## Gemini (по желанию)

Для анализа кода, описания ошибок и расстановки приоритетов укажите `GEMINI_API_KEY` в файле `.env` рядом с `app.py`. Если файла нет, скопируйте `.env.example` в `.env`.

Ruff работает без ключа. При использовании Gemini выбранные данные отправляются в Google.
