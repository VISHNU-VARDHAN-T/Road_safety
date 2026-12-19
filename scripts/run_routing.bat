@echo off
setlocal
cd /d "%~dp0..\routing-service"
if not exist .venv py -m venv .venv
call .venv\Scripts\activate.bat
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
