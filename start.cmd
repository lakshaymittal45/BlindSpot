@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 python -m venv .venv
 .venv\Scripts\python -m pip install -r requirements.lock
)
.venv\Scripts\python -m uvicorn server:app --app-dir backend --host 127.0.0.1 --port 8765

