@echo off
setlocal
cd /d "%~dp0..\backend"
if not exist .venv py -m venv .venv
call .venv\Scripts\activate.bat
pip install -r requirements.txt
if not defined DATABASE_URL set DATABASE_URL=postgresql+psycopg2://resq:resqpass@localhost:5432/resqcorridor
if not defined ROUTING_SERVICE_URL set ROUTING_SERVICE_URL=http://127.0.0.1:8001
alembic upgrade head
if errorlevel 1 exit /b 1
python seed_demo_data.py
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
