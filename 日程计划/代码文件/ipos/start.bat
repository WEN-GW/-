@echo off
title HK-iPOS 点餐机 - 服务运行中（关掉这个窗口服务就停了）
cd /d "%~dp0"

if exist "%~dp0.venv\Scripts\python.exe" (set PY=%~dp0.venv\Scripts\python.exe) else (set PY=D:\Python\python.exe)

echo 正在启动服务：http://127.0.0.1:8000/
start "" cmd /c "timeout /t 3 /nobreak >nul && start http://127.0.0.1:8000/"
"%PY%" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
pause >nul
