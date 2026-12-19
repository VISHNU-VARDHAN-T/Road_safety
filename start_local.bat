@echo off
setlocal
cd /d "%~dp0"
if not exist .env (
  copy .env.example .env >nul
  echo Created .env. Change JWT_SECRET_KEY before public sharing.
)
docker compose up --build -d
if errorlevel 1 exit /b 1
echo ResQCorridor UI: http://localhost:8080
echo API docs: http://localhost:8080/docs
docker compose ps
