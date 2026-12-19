@echo off
setlocal
cd /d "%~dp0..\frontend"
call npm install
if errorlevel 1 exit /b 1
set VITE_API_BASE_URL=/api/v1
set VITE_WS_URL=/api/v1
set VITE_DEV_API_TARGET=http://127.0.0.1:8000
npm run dev
